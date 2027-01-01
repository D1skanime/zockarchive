# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from . import catalog_visibility
from .roms_shared import *


class RomCoreMixin:
    @staticmethod
    def _get_locked_owned_media_rom(
        session: Session, rom_id: int, expected_updated_at: datetime | None = None
    ) -> Rom | None:
        """Shared by `ParentCoverMutationMixin` and `RomMediaMutationMixin`.

        Defined directly on the concrete handler so it always wins the MRO
        lookup over either mixin's `raise NotImplementedError` stub.
        """
        predicates = [Rom.id == rom_id]
        if expected_updated_at is not None:
            predicates.append(Rom.updated_at == expected_updated_at)
        return session.scalar(
            select(Rom)
            .options(
                selectinload(Rom.owned_media).selectinload(RomOwnedMedia.placements),
                selectinload(Rom.owned_media_placements),
                selectinload(Rom.owned_media_selection_states),
                selectinload(Rom.owned_background_audio),
            )
            .where(and_(*predicates))
            .with_for_update(of=Rom)
        )

    @staticmethod
    def _get_locked_local_background_audio_rom(
        session: Session, rom_id: int, expected_updated_at: datetime
    ) -> Rom | None:
        return session.scalar(
            select(Rom)
            .options(
                selectinload(Rom.files),
                selectinload(Rom.local_background_audio),
            )
            .where(Rom.id == rom_id, Rom.updated_at == expected_updated_at)
            .with_for_update(of=Rom)
        )

    def _get_pc_dlc_component(
        self,
        session: Session,
        rom_id: int,
        component_id: int,
        expected_updated_at: datetime | None = None,
        *,
        with_owned_media: bool = False,
        with_notes: bool = False,
    ) -> RomComponent | None:
        """Shared by the PC component media/notes mixins below.

        Defined directly on the concrete handler for the same MRO reason as
        `_get_locked_owned_media_rom` above: a method on the concrete class
        always wins over any mixin's stub, regardless of mixin order.
        """
        options = []
        if with_owned_media:
            options.append(
                selectinload(RomComponent.owned_media).selectinload(
                    RomComponentOwnedMedia.placements
                )
            )
        if with_notes:
            options.append(selectinload(RomComponent.notes))
        predicates = [
            RomComponent.id == component_id,
            RomComponent.rom_id == rom_id,
            RomComponent.kind.in_((RomComponentKind.DLC, RomComponentKind.EXTRA)),
        ]
        if expected_updated_at is not None:
            predicates.append(RomComponent.updated_at == expected_updated_at)
        return session.scalar(
            select(RomComponent).options(*options).where(and_(*predicates))
        )

    @begin_session
    @with_details
    def add_rom(
        self,
        rom: Rom,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Rom:
        from sqlalchemy import inspect
        from sqlalchemy.orm.attributes import NO_VALUE

        from handler.database.catalog_platform_fence import (
            lock_catalog_platforms,
            lock_catalog_rom_platform,
        )
        from handler.database.rom_version_tracking import (
            merge_rom_with_scan_version_tracking,
        )
        from handler.scan_collection_policy import guard_scan_rom_publication

        platforms = set()
        if rom.platform_id is not None:
            platforms.add(rom.platform_id)
        related = inspect(rom).attrs.platform.loaded_value
        if related is not NO_VALUE and related is not None:
            if related.id is None:
                raise ValueError("ROM platform is not persistent")
            platforms.add(related.id)
        if rom.id is None:
            lock_catalog_platforms(session, platforms)
        else:
            lock_catalog_rom_platform(session, rom.id, platforms)
        guard_scan_rom_publication(session, rom)
        rom = merge_rom_with_scan_version_tracking(session, rom)

        return session.scalar(query.filter_by(id=rom.id).limit(1))

    @begin_session
    @with_details
    def get_rom(
        self,
        id: int,
        *,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        return session.scalar(
            query.where(catalog_visibility.public_catalog_predicate())
            .filter_by(id=id)
            .limit(1)
        )

    @begin_session
    @with_details
    def get_physical_rom(
        self,
        id: int,
        *,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Read scan evidence independently of public catalog visibility."""
        return session.scalar(
            query.where(catalog_visibility.physical_catalog_predicate())
            .filter_by(id=id)
            .limit(1)
        )

    @begin_session
    @with_simple_details
    def get_rom_simple(
        self,
        id: int,
        *,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Get a rom by ID with only the loads `SimpleRomSchema` needs."""
        return session.scalar(
            query.where(catalog_visibility.public_catalog_predicate())
            .filter_by(id=id)
            .limit(1)
        )

    @begin_session
    @with_simple_details
    def get_physical_rom_simple(
        self,
        id: int,
        *,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Read the minimal physical ROM projection for scan processing."""
        return session.scalar(
            query.where(catalog_visibility.physical_catalog_predicate())
            .filter_by(id=id)
            .limit(1)
        )

    @begin_session
    @with_details
    def get_roms_by_ids(
        self,
        ids: list[int],
        *,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Sequence[Rom]:
        """Get multiple ROMs by their IDs."""
        if not ids:
            return []
        return session.scalars(
            query.where(catalog_visibility.public_catalog_predicate()).filter(
                Rom.id.in_(ids)
            )
        ).all()

    def get_files_for_roms(
        self,
        rom_ids: list[int],
        *,
        session: Session,
    ) -> dict[int, list[RomFile]]:
        """Return {rom_id: [RomFile, ...]} for the given rom IDs in a single query.

        Used by the list endpoint to serialize files without relying on the
        query's relationship eager-load surviving pagination.
        """
        if not rom_ids:
            return {}

        files = session.scalars(
            select(RomFile).where(RomFile.rom_id.in_(rom_ids))
        ).all()

        buckets: dict[int, list[RomFile]] = {rom_id: [] for rom_id in rom_ids}
        for file in files:
            buckets[file.rom_id].append(file)

        return buckets

    def get_siblings_for_roms(
        self,
        rom_ids: list[int],
        user_id: int,
        *,
        session: Session,
        hidden_platform_ids: Sequence[int] | None = None,
        hidden_rom_ids: Sequence[int] | None = None,
    ) -> dict[int, list[tuple[Rom, bool]]]:
        """Return {rom_id: [(sibling Rom, is_main_sibling), ...]} in a single query.

        Joins sibling_roms → roms (only the columns SiblingRomSchema needs) and
        left-joins rom_user for the requesting user, so the per-user
        `is_main_sibling` flag is resolved without hydrating the wide roms table
        or its JSON metadata on every page. Siblings hidden from the caller
        (their platform or the sibling itself) are excluded.
        """
        if not rom_ids:
            return {}

        query = (
            select(
                SiblingRom.rom_id,
                Rom,
                func.coalesce(RomUser.is_main_sibling, false()).label(
                    "is_main_sibling"
                ),
            )
            .join(Rom, Rom.id == SiblingRom.sibling_rom_id)
            .outerjoin(
                RomUser,
                and_(
                    RomUser.rom_id == SiblingRom.sibling_rom_id,
                    RomUser.user_id == user_id,
                ),
            )
            .where(
                SiblingRom.rom_id.in_(rom_ids),
                catalog_visibility.public_catalog_predicate(),
            )
            .options(
                load_only(
                    Rom.name,
                    Rom.fs_name_no_tags,
                    Rom.fs_name_no_ext,
                )
            )
        )
        if hidden_platform_ids:
            query = query.where(Rom.platform_id.not_in(hidden_platform_ids))
        if hidden_rom_ids:
            query = query.where(Rom.id.not_in(hidden_rom_ids))

        rows = session.execute(query).all()

        # Dedupe by (parent rom, sibling id) so a duplicate join row doesn't
        # surface the same sibling twice on the wire.
        seen: dict[int, set[int]] = {rom_id: set() for rom_id in rom_ids}
        buckets: dict[int, list[tuple[Rom, bool]]] = {rom_id: [] for rom_id in rom_ids}
        for rom_id, sibling, is_main in rows:
            if sibling.id in seen[rom_id]:
                continue
            seen[rom_id].add(sibling.id)
            buckets[rom_id].append((sibling, bool(is_main)))

        return buckets

    def filter_by_platform_id(self, query: Query, platform_id: int):
        return query.filter(Rom.platform_id == platform_id)

    def _filter_by_platform_ids(
        self, query: Query, platform_ids: Sequence[int]
    ) -> Query:
        return query.filter(Rom.platform_id.in_(platform_ids))

    def _filter_by_collection_id(self, query: Query, collection_id: int):
        # `collections_roms` is keyed on (collection_id, rom_id), so membership
        # is an indexed subquery rather than a list of ids fetched into Python.
        return query.filter(
            Rom.id.in_(
                select(CollectionRom.rom_id).where(
                    CollectionRom.collection_id == collection_id
                )
            )
        )

    def _filter_by_virtual_collection_id(
        self, query: Query, session: Session, virtual_collection_id: str
    ):
        from . import db_collection_handler

        return query.filter(
            Rom.id.in_(
                db_collection_handler.get_virtual_collection_rom_ids(
                    virtual_collection_id
                )
            )
        )

    def _filter_by_smart_collection_id(
        self,
        query: Query,
        session: Session,
        smart_collection_id: int,
        user_id: int | None,
    ):
        from . import db_collection_handler

        smart_collection = db_collection_handler.get_smart_collection(
            smart_collection_id, session=session
        )
        if not smart_collection:
            return query.filter(false())

        member_ids = self._join_rom_user(select(Rom.id), user_id)
        return query.filter(
            Rom.id.in_(
                db_collection_handler.build_smart_collection_query(
                    query=member_ids,  # type: ignore
                    smart_collection=smart_collection,
                    user_id=user_id,
                    session=session,
                )
            )
        )

    def _join_rom_user(self, query: Select, user_id: int | None) -> Select:
        if not user_id:
            return query

        return query.outerjoin(
            RomUser, and_(RomUser.rom_id == Rom.id, RomUser.user_id == user_id)
        )

    @begin_session
    def get_smart_collection_matches(
        self,
        *,
        smart_collection: SmartCollection,
        rom_ids: Iterable[int],
        user_id: int | None,
        session: Session = None,  # type: ignore
    ) -> set[int]:
        """Which of `rom_ids` currently match the collection's criteria.

        Restricting the criteria to a few ids keeps this an indexed lookup, so a
        caller can ask whether one ROM moved without scanning the library.
        """
        from . import db_collection_handler

        query = self._join_rom_user(select(Rom.id), user_id).filter(Rom.id.in_(rom_ids))
        return set(
            session.scalars(
                db_collection_handler.build_smart_collection_query(
                    query=query,  # type: ignore
                    smart_collection=smart_collection,
                    user_id=user_id,
                    session=session,
                )
            )
        )

    def _build_fulltext_boolean_query(self, term: str) -> str | None:
        words = FULLTEXT_BOOLEAN_OPERATORS_REGEX.sub(" ", term).split()
        if not words or any(len(word) < FULLTEXT_MIN_TOKEN_SIZE for word in words):
            return None
        return " ".join(f"+{word}*" for word in words)

    def _build_fulltext_relevance(self, search_term: str) -> str | None:
        parts: list[str] = []
        for term in search_term.split("|"):
            words = FULLTEXT_BOOLEAN_OPERATORS_REGEX.sub(" ", term).split()
            if len(words) > 1:
                parts.append('"' + " ".join(words) + '"')
        return " ".join(parts) if parts else None

    def _build_name_conditions(self, terms: Sequence[str]) -> list[Any]:
        """Match the term against the ROM's name and filename."""
        if ROMM_DB_DRIVER in ("mariadb", "mysql"):
            match_clauses: list[Any] = []
            for idx, term in enumerate(terms):
                boolean_query = self._build_fulltext_boolean_query(term)
                if boolean_query is None:
                    match_clauses = []
                    break

                digest = hashlib.blake2s(term.encode(), digest_size=4).hexdigest()
                param = f"fulltext_search_{digest}_{idx}"
                match_clauses.append(
                    text(
                        f"MATCH(roms.name, roms.fs_name) "
                        f"AGAINST(:{param} IN BOOLEAN MODE)"
                    ).bindparams(**{param: boolean_query})
                )
            if match_clauses:
                return match_clauses

        # psql and full-text fallback
        term_conditions = []
        for term in terms:
            word_conditions = [
                or_(Rom.fs_name.ilike(f"%{word}%"), Rom.name.ilike(f"%{word}%"))
                for word in term.split()
            ]
            if word_conditions:
                term_conditions.append(and_(*word_conditions))
        return term_conditions

    def _build_hash_selects(self, terms: Iterable[str]) -> list[Select]:
        """Id-yielding selects for terms shaped like a hash digest.

        A ROM's own hashes and its files' are queried separately so each side
        keeps its own index. Returns nothing when no term looks like a digest,
        which is the case for every ordinary name search.
        """
        rom_predicates: list[ColumnElement[bool]] = []
        file_predicates: list[ColumnElement[bool]] = []

        for term in terms:
            rom_columns = ROM_HASH_COLUMNS_BY_DIGEST_LENGTH.get(len(term))
            if rom_columns is None or not HEX_DIGEST_REGEX.fullmatch(term):
                continue
            digest = term.lower()
            rom_predicates.extend(column == digest for column in rom_columns)
            file_predicates.extend(
                column == digest
                for column in ROM_FILE_HASH_COLUMNS_BY_DIGEST_LENGTH[len(term)]
            )

        if not rom_predicates:
            return []

        return [
            select(Rom.id).where(or_(*rom_predicates)),
            select(RomFile.rom_id.label("id")).where(or_(*file_predicates)),
        ]
