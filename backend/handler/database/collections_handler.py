import functools
from collections.abc import Sequence
from datetime import datetime, timezone

from sqlalchemy import (
    Select,
    and_,
    delete,
    func,
    insert,
    inspect,
    literal,
    or_,
    select,
    tuple_,
    union_all,
    update,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import (
    Query,
    QueryableAttribute,
    Session,
    load_only,
    noload,
    selectinload,
)
from sqlalchemy.orm.attributes import NO_VALUE, set_committed_value

from decorators.database import begin_session
from models.collection import (
    Collection,
    CollectionRom,
    VirtualCollection,
    VirtualCollectionRom,
)
from models.rom import Rom

from . import catalog_visibility
from .collection_write_fence import (
    lock_collection_membership,
    lock_new_collection_members,
    retry_collection_conflict,
)
from .smart_collections_handler import SmartCollectionMixin

MAX_VIRTUAL_COLLECTION_COVERS = 5

# Collections per UNION ALL statement, to keep any single statement small.
COVERS_BATCH_SIZE = 100


def with_roms(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        kwargs["query"] = select(Collection).options(
            selectinload(
                Collection.roms.and_(catalog_visibility.public_catalog_predicate())
            )
            .load_only(
                Rom.id,
                Rom.path_cover_s,
                Rom.path_cover_l,
            )
            .options(noload(Rom.platform), noload(Rom.metadatum))
        )
        if not catalog_visibility.public_catalog_is_unrestricted():
            # Replace membership already loaded through a physical session.
            kwargs["query"] = kwargs["query"].execution_options(populate_existing=True)
        return func(*args, **kwargs)

    return wrapper


class DBCollectionsHandler(SmartCollectionMixin):
    @retry_collection_conflict
    @begin_session
    @with_roms
    def add_collection(
        self,
        collection: Collection,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Collection:
        loaded_roms = inspect(collection).attrs.roms.loaded_value
        if loaded_roms is not NO_VALUE:
            if any(rom.id is None for rom in loaded_roms):
                raise ValueError("Collection members must already exist")
            requested = [rom.id for rom in loaded_roms if rom.id is not None]
            if collection.id is None:
                lock_new_collection_members(session, requested)
            else:
                lock_collection_membership(session, collection.id, requested)
        collection = session.merge(collection)
        session.flush()

        return session.scalar(query.filter_by(id=collection.id).limit(1))

    @begin_session
    @with_roms
    def get_collection(
        self,
        id: int,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Collection | None:
        return session.scalar(query.filter_by(id=id).limit(1))

    @begin_session
    @with_roms
    def get_collection_by_name(
        self,
        name: str,
        user_id: int,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Collection | None:
        return session.scalar(query.filter_by(name=name, user_id=user_id).limit(1))

    @begin_session
    @with_roms
    def get_favorite_collection(
        self,
        user_id: int,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Collection | None:
        return session.scalar(
            query.filter_by(is_favorite=True, user_id=user_id).limit(1)
        )

    @begin_session
    @with_roms
    def get_collections(
        self,
        updated_after: datetime | None = None,
        only_fields: Sequence[QueryableAttribute] | None = None,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Sequence[Collection]:
        if updated_after:
            query = query.filter(Collection.updated_at > updated_after)

        if only_fields:
            query = query.options(load_only(*only_fields))

        return session.scalars(query.order_by(Collection.name.asc())).unique().all()

    @retry_collection_conflict
    @begin_session
    @with_roms
    def update_collection(
        self,
        id: int,
        data: dict,
        rom_ids: list[int] | None = None,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Collection:
        if rom_ids is not None:
            _, locked_ids = lock_collection_membership(session, id, rom_ids)
        session.execute(
            update(Collection)
            .where(Collection.id == id)
            .values(**data)
            .execution_options(synchronize_session="evaluate")
        )

        if rom_ids is not None:
            # Delete all existing CollectionRom entries for this collection
            session.execute(
                delete(CollectionRom).where(CollectionRom.collection_id == id)
            )
            # Insert new CollectionRom entries for this collection
            if rom_ids:
                # Filter out rom_ids that no longer exist in the roms table to
                # avoid foreign key constraint violations (e.g. after a rescan)
                valid_rom_ids = locked_ids.intersection(rom_ids)
                if valid_rom_ids:
                    session.execute(
                        insert(CollectionRom),
                        [
                            {"collection_id": id, "rom_id": rom_id}
                            for rom_id in valid_rom_ids
                        ],
                    )

        return session.scalar(query.filter_by(id=id).limit(1))

    @retry_collection_conflict
    @begin_session
    @with_roms
    def add_roms_to_collection(
        self,
        id: int,
        rom_ids: list[int],
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Collection:
        if rom_ids:
            existing_ids, locked_ids = lock_collection_membership(session, id, rom_ids)
            valid_rom_ids = locked_ids.intersection(rom_ids)
            new_ids = valid_rom_ids - existing_ids
            if new_ids:
                try:
                    with session.begin_nested():
                        session.execute(
                            insert(CollectionRom),
                            [
                                {"collection_id": id, "rom_id": rom_id}
                                for rom_id in new_ids
                            ],
                        )
                except IntegrityError:
                    # Concurrent request inserted the same rows; data is consistent
                    pass
                session.execute(
                    update(Collection)
                    .where(Collection.id == id)
                    .values(updated_at=datetime.now(timezone.utc))
                    .execution_options(synchronize_session="evaluate")
                )

        return session.scalar(query.filter_by(id=id).limit(1))

    @retry_collection_conflict
    @begin_session
    @with_roms
    def remove_roms_from_collection(
        self,
        id: int,
        rom_ids: list[int],
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Collection:
        if rom_ids:
            lock_collection_membership(session, id, rom_ids)
            result = session.execute(
                delete(CollectionRom).where(
                    CollectionRom.collection_id == id,
                    CollectionRom.rom_id.in_(rom_ids),
                )
            )
            if result.rowcount > 0:
                session.execute(
                    update(Collection)
                    .where(Collection.id == id)
                    .values(updated_at=datetime.now(timezone.utc))
                    .execution_options(synchronize_session="evaluate")
                )

        return session.scalar(query.filter_by(id=id).limit(1))

    @retry_collection_conflict
    @begin_session
    def delete_collection(
        self,
        id: int,
        session: Session = None,  # type: ignore
    ) -> None:
        lock_collection_membership(session, id)
        session.execute(
            delete(Collection)
            .where(Collection.id == id)
            .execution_options(synchronize_session="evaluate")
        )

    # Virtual collections
    def _attach_covers(
        self,
        session: Session,
        collections: Sequence[VirtualCollection],
        visibility=None,
    ) -> None:
        """Fill in each collection's covers from its membership rows.

        The view deliberately doesn't aggregate covers: on a large library that
        is megabytes of cover paths per request, while callers render a handful.

        Each collection gets its own primary-key lookup capped at
        MAX_VIRTUAL_COLLECTION_COVERS rows, batched into UNION ALL statements,
        so the cost follows the number of collections rather than the size of
        the library.
        """
        if not collections:
            return

        def covers_select(collection: VirtualCollection) -> Select:
            return (
                select(
                    VirtualCollectionRom.type,
                    VirtualCollectionRom.name,
                    VirtualCollectionRom.path_cover_s,
                    VirtualCollectionRom.path_cover_l,
                )
                .join(Rom, Rom.id == VirtualCollectionRom.rom_id)
                .where(
                    (
                        visibility
                        if visibility is not None
                        else catalog_visibility.public_catalog_predicate()
                    ),
                    VirtualCollectionRom.type == collection.type,
                    VirtualCollectionRom.name == collection.name,
                    or_(
                        VirtualCollectionRom.path_cover_s != "",
                        VirtualCollectionRom.path_cover_l != "",
                    ),
                )
                .order_by(VirtualCollectionRom.rom_id)
                .limit(MAX_VIRTUAL_COLLECTION_COVERS)
            )

        covers: dict[tuple[str, str], tuple[list[str], list[str]]] = {}
        for start in range(0, len(collections), COVERS_BATCH_SIZE):
            batch = collections[start : start + COVERS_BATCH_SIZE]
            selects = [covers_select(collection) for collection in batch]
            statement = selects[0] if len(selects) == 1 else union_all(*selects)

            for row in session.execute(statement).all():
                small, large = covers.setdefault((row.type, row.name), ([], []))
                if row.path_cover_s:
                    small.append(row.path_cover_s)
                if row.path_cover_l:
                    large.append(row.path_cover_l)

        for collection in collections:
            small, large = covers.get((collection.type, collection.name), ([], []))
            collection.path_covers_s = small
            collection.path_covers_l = large

    def _virtual_visibility(self, hidden_platform_ids, hidden_rom_ids):
        return and_(
            catalog_visibility.public_catalog_predicate(),
            Rom.platform_id.not_in(hidden_platform_ids),
            Rom.id.not_in(hidden_rom_ids),
        )

    def _visible_virtual_groups(self, visibility) -> Select:
        """Apply the catalog threshold before caller-specific exclusions."""
        return (
            select(VirtualCollectionRom.type, VirtualCollectionRom.name)
            .join(Rom, Rom.id == VirtualCollectionRom.rom_id)
            .where(visibility)
            .group_by(VirtualCollectionRom.type, VirtualCollectionRom.name)
            .having(func.count(func.distinct(VirtualCollectionRom.rom_id)) > 2)
        )

    def _restrict_virtual_members(
        self, session: Session, collections: Sequence[VirtualCollection], visibility
    ) -> None:
        for collection in collections:
            visible_ids = set(
                session.scalars(
                    select(VirtualCollectionRom.rom_id)
                    .join(Rom, Rom.id == VirtualCollectionRom.rom_id)
                    .where(
                        VirtualCollectionRom.type == collection.type,
                        VirtualCollectionRom.name == collection.name,
                        visibility,
                    )
                ).all()
            )
            set_committed_value(collection, "rom_ids", visible_ids)

    @begin_session
    def get_virtual_collection(
        self,
        id: str,
        hidden_platform_ids: Sequence[int] = (),
        hidden_rom_ids: Sequence[int] = (),
        session: Session = None,  # type: ignore
    ) -> VirtualCollection | None:
        name, type = VirtualCollection.from_id(id)
        query = select(VirtualCollection).filter_by(name=name, type=type).limit(1)
        visibility = self._virtual_visibility(hidden_platform_ids, hidden_rom_ids)
        restricted = (
            bool(hidden_platform_ids or hidden_rom_ids)
            or not catalog_visibility.public_catalog_is_unrestricted()
        )
        if restricted:
            query = query.where(
                tuple_(VirtualCollection.type, VirtualCollection.name).in_(
                    self._visible_virtual_groups(
                        catalog_visibility.public_catalog_predicate()
                    )
                )
            ).execution_options(populate_existing=True)
        collection = session.scalar(query)
        if collection:
            if restricted:
                self._restrict_virtual_members(session, [collection], visibility)
            self._attach_covers(session, [collection], visibility)

        return collection

    @begin_session
    def get_virtual_collections(
        self,
        type: str,
        limit: int | None = None,
        only_fields: Sequence[QueryableAttribute] | None = None,
        hidden_platform_ids: Sequence[int] = (),
        hidden_rom_ids: Sequence[int] = (),
        session: Session = None,  # type: ignore
    ) -> Sequence[VirtualCollection]:
        query = (
            select(VirtualCollection)
            .filter(or_(VirtualCollection.type == type, literal(type == "all")))
            .limit(limit)
            .order_by(VirtualCollection.name.asc())
        )

        visibility = self._virtual_visibility(hidden_platform_ids, hidden_rom_ids)
        restricted = (
            bool(hidden_platform_ids or hidden_rom_ids)
            or not catalog_visibility.public_catalog_is_unrestricted()
        )
        if restricted:
            query = query.where(
                tuple_(VirtualCollection.type, VirtualCollection.name).in_(
                    self._visible_virtual_groups(
                        catalog_visibility.public_catalog_predicate()
                    )
                )
            ).execution_options(populate_existing=True)

        if only_fields:
            # Identifier-only callers never render covers.
            query = query.options(load_only(*only_fields))
            return session.scalars(query).unique().all()

        collections = session.scalars(query).unique().all()
        if restricted:
            self._restrict_virtual_members(session, collections, visibility)
        self._attach_covers(session, collections, visibility)

        return collections

    def get_virtual_collection_rom_ids(self, id: str) -> Select:
        """Select the rom ids of a virtual collection, as an indexed subquery."""
        name, type = VirtualCollection.from_id(id)
        return (
            select(VirtualCollectionRom.rom_id)
            .join(Rom, Rom.id == VirtualCollectionRom.rom_id)
            .where(
                catalog_visibility.public_catalog_predicate(),
                VirtualCollectionRom.type == type,
                VirtualCollectionRom.name == name,
            )
        )
