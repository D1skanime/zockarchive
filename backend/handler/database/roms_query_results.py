# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from . import catalog_visibility
from .catalog_source_mutation import (
    lock_source_mutation,
    source_mutation_read_committed,
)
from .roms_shared import *
from .roms_shared import _filter_values_cache_version, _store_versioned_cache


class RomQueryResultsMixin:
    def get_physical_roms_scalar(self, **kwargs) -> Sequence[Rom]:
        """List physical scan inputs without applying public visibility."""
        return self.get_roms_scalar(_physical=True, **kwargs)

    @begin_session
    def get_rom_filesystem_paths(
        self, platform_id: int, *, session: Session = None  # type: ignore
    ):
        """Project known source identities without generic catalog filters."""
        return session.execute(
            select(Rom.fs_name, Rom.fs_path).where(
                Rom.platform_id == platform_id,
                catalog_visibility.physical_catalog_predicate(),
            )
        ).all()

    @serialized_owned_write
    @begin_session
    def get_roms_scalar(
        self,
        *,
        only_fields: Sequence[QueryableAttribute] | None = None,
        _physical: bool = False,
        session: Session = None,  # type: ignore
        **kwargs,
    ) -> Sequence[Rom]:
        query, _ = self.get_roms_query(
            order_by=kwargs.get("order_by", ""),
            order_dir=kwargs.get("order_dir", "asc"),
            search_term=kwargs.get("search_term", None),
            user_id=kwargs.get("user_id", None),
            _physical=_physical,
            session=session,
        )

        if only_fields:
            query = query.options(load_only(*only_fields))

        roms = self.filter_roms(
            query=query,
            platform_ids=kwargs.get("platform_ids", None),
            collection_id=kwargs.get("collection_id", None),
            virtual_collection_id=kwargs.get("virtual_collection_id", None),
            smart_collection_id=kwargs.get("smart_collection_id", None),
            search_term=kwargs.get("search_term", None),
            matched=kwargs.get("matched", None),
            favorite=kwargs.get("favorite", None),
            duplicate=kwargs.get("duplicate", None),
            last_played=kwargs.get("last_played", None),
            playable=kwargs.get("playable", None),
            has_ra=kwargs.get("has_ra", None),
            has_saves=kwargs.get("has_saves", None),
            has_states=kwargs.get("has_states", None),
            has_soundtrack=kwargs.get("has_soundtrack", None),
            missing=kwargs.get("missing", None),
            verified=kwargs.get("verified", None),
            genres=kwargs.get("genres", None),
            themes=kwargs.get("themes", None),
            franchises=kwargs.get("franchises", None),
            collections=kwargs.get("collections", None),
            companies=kwargs.get("companies", None),
            age_ratings=kwargs.get("age_ratings", None),
            statuses=kwargs.get("statuses", None),
            regions=kwargs.get("regions", None),
            languages=kwargs.get("languages", None),
            player_counts=kwargs.get("player_counts", None),
            metadata_providers=kwargs.get("metadata_providers", None),
            tags=kwargs.get("tags", None),
            # Logic operators for multi-value filters
            genres_logic=kwargs.get("genres_logic", "any"),
            themes_logic=kwargs.get("themes_logic", "any"),
            franchises_logic=kwargs.get("franchises_logic", "any"),
            collections_logic=kwargs.get("collections_logic", "any"),
            companies_logic=kwargs.get("companies_logic", "any"),
            age_ratings_logic=kwargs.get("age_ratings_logic", "any"),
            regions_logic=kwargs.get("regions_logic", "any"),
            languages_logic=kwargs.get("languages_logic", "any"),
            statuses_logic=kwargs.get("statuses_logic", "any"),
            player_counts_logic=kwargs.get("player_counts_logic", "any"),
            metadata_providers_logic=kwargs.get("metadata_providers_logic", "any"),
            tags_logic=kwargs.get("tags_logic", "any"),
            user_id=kwargs.get("user_id", None),
            group_by_meta_id=kwargs.get("group_by_meta_id", False),
            include_files=kwargs.get("include_files", False),
            hidden_platform_ids=kwargs.get("hidden_platform_ids", None),
            hidden_rom_ids=kwargs.get("hidden_rom_ids", None),
            _physical=_physical,
            session=session,
        )
        return session.scalars(roms).all()

    @begin_session
    def get_hidden_rom_ids_among(
        self,
        rom_ids: Sequence[int],
        hidden_platform_ids: Sequence[int] | None,
        hidden_rom_ids: Sequence[int] | None,
        session: Session = None,  # type: ignore
    ) -> set[int]:
        """Of `rom_ids`, the subset hidden from the caller (own hide or platform)."""
        candidates = set(rom_ids)
        hide: set[int] = candidates & set(hidden_rom_ids or [])
        if hidden_platform_ids and candidates:
            rows = session.scalars(
                select(Rom.id).where(
                    Rom.id.in_(candidates),
                    Rom.platform_id.in_(hidden_platform_ids),
                )
            ).all()
            hide.update(rows)
        return hide

    @begin_session
    def with_char_index(
        self,
        query: Query,
        order_by_attr: Any,
        *,
        cache_key: str | None = None,
        order_dir: str = "asc",
        session: Session = None,  # type: ignore
    ) -> list[tuple[str, int]]:
        redis_key: str | None = None
        version: str | None = None
        if cache_key and catalog_visibility.public_catalog_is_unrestricted():
            version = _filter_values_cache_version()
            redis_key = f"char_index:{cache_key}:v{version}"
            cached = sync_cache.get(redis_key)
            if cached is not None:
                return json.loads(cached)

        # Drop any ordering carried over from the main query (e.g. search relevance).
        # This builds its own positional ordering below.
        query = query.order_by(None)

        if not isinstance(order_by_attr.type, (String, Text)):
            order_by_attr = Rom.name_sort_key

        # The alpha-strip only needs each first letter's starting offset, not a
        # positional number for every row. Counting rows per letter and
        # accumulating those counts avoids row_number() over the whole library,
        # which forced a full materialization + filesort on large libraries.
        descending = order_dir.lower() == "desc"
        letter = func.substring(order_by_attr, 1, 1)
        counts = (
            query.with_only_columns(  # type: ignore
                letter.label("letter"), func.count().label("count")
            )
            .group_by(letter)
            .order_by(letter.desc() if descending else letter.asc())
        )

        # Walk the letters in the same direction the client paginates over, so
        # each letter's offset is the count of rows that sort before it.
        result: list[tuple[str, int]] = []
        offset = 0
        for value, count in session.execute(counts).all():
            if value is not None:
                result.append((value, offset))
            offset += count
        result.sort(key=lambda entry: entry[0])
        if redis_key is not None and version is not None:
            _store_versioned_cache(redis_key, version, result)
        return result

    @begin_session
    def get_rom_id_index(
        self,
        query: Query,
        *,
        cache_key: str | None = None,
        session: Session = None,  # type: ignore
    ) -> list[int]:
        """Return every matching rom id in query order.

        The list backs the gallery's virtual scroll, so it spans the whole
        result set (not a page) and is recomputed on every request. Building it
        runs the sibling-dedup window over the full library, so the unscoped
        case is memoised under the same versioned cache as the other gallery
        sidecars.
        """
        redis_key: str | None = None
        version: str | None = None
        if cache_key and catalog_visibility.public_catalog_is_unrestricted():
            version = _filter_values_cache_version()
            redis_key = f"rom_id_index:{cache_key}:v{version}"
            cached = sync_cache.get(redis_key)
            if cached is not None:
                return json.loads(cached)

        ids = list(session.scalars(query.with_only_columns(Rom.id)).all())  # type: ignore

        if redis_key is not None and version is not None:
            _store_versioned_cache(redis_key, version, ids)
        return ids

    @begin_session
    def get_rom_count(
        self,
        query: Query,
        *,
        session: Session = None,  # type: ignore
    ) -> int:
        """Count matching roms without materialising their ids.

        For callers that need a page and its total but not the full
        ordered id list, so the database can serve the page from the
        sort index instead of scanning the whole library.
        """
        return (
            session.scalar(
                select(func.count()).select_from(query.order_by(None).subquery())
            )
            or 0
        )

    @begin_session
    def get_roms_by_fs_name(
        self,
        platform_id: int,
        fs_names: Iterable[str],
        session: Session = None,  # type: ignore
    ) -> dict[str, Rom]:
        """Retrieve a dictionary of roms by their filesystem names.

        Eager-loads only `platform` (used downstream by the scan loop via
        `rom.platform_slug` / `rom.platform.fs_slug`). This deliberately
        avoids `with_details`, whose full relationship eager-load is
        wasted work for the scan-skip decision on large platforms.
        """
        roms = (
            session.scalars(
                select(Rom)
                .options(
                    selectinload(Rom.platform),
                )
                .where(
                    and_(
                        catalog_visibility.physical_catalog_predicate(),
                        Rom.platform_id == platform_id,
                        Rom.fs_name.in_(fs_names),
                    )
                )
            )
            .unique()
            .all()
        )

        # A name alone cannot distinguish sources in different mapped folders.
        # Ambiguous names must never select a legacy row for implicit rebinding.
        result = {}
        ambiguous = set()
        for rom in roms:
            if rom.fs_name in result:
                ambiguous.add(rom.fs_name)
            else:
                result[rom.fs_name] = rom
        return {name: rom for name, rom in result.items() if name not in ambiguous}

    @begin_session
    def get_roms_by_filesystem_identity(self, platform_id, identities, *, session=None):
        from sqlalchemy import tuple_

        rows = (
            session.scalars(
                select(Rom)
                .options(selectinload(Rom.platform))
                .where(
                    catalog_visibility.physical_catalog_predicate(),
                    Rom.platform_id == platform_id,
                    tuple_(Rom.fs_path, Rom.fs_name).in_(identities),
                )
            )
            .unique()
            .all()
        )
        return {(rom.fs_path, rom.fs_name): rom for rom in rows}

    @begin_session
    @source_mutation_read_committed
    def update_rom(
        self,
        id: int,
        data: dict,
        session: Session = None,  # type: ignore
        *,
        expected_updated_at: datetime | None = None,
    ) -> Rom | None:
        from sqlalchemy.exc import IntegrityError
        from sqlalchemy.orm import lazyload

        from handler.database.catalog_platform_fence import lock_catalog_rom_platform
        from handler.database.catalog_source_fence import (
            CatalogSourceConflict,
            is_logical_source_conflict,
        )
        from handler.database.rom_version_tracking import (
            update_rom_with_scan_version_tracking,
        )
        from handler.scan_collection_policy import guard_scan_rom_publication

        platforms = (data["platform_id"],) if "platform_id" in data else ()
        lock_source_mutation(session, id, data)
        lock_catalog_rom_platform(session, id, platforms)
        current = session.scalar(
            select(Rom)
            .where(Rom.id == id)
            .options(lazyload("*"))
            .with_for_update(of=Rom)
            .execution_options(populate_existing=True)
        )
        if (
            expected_updated_at is not None
            and session.scalar(
                select(Rom.id).where(
                    Rom.id == id, Rom.updated_at == expected_updated_at
                )
            )
            is None
        ):
            return None
        if current is not None:
            guard_scan_rom_publication(session, current, data)
        if "name" in data and "name_sort_key" not in data:
            # Re-derive the key from the new name, but only when the stored key
            # is still the derived value (i.e. not a manual override). Mirrors
            # the `@validates` logic, which the bulk update() bypasses.
            existing = session.query(Rom).filter_by(id=id).one()
            if (
                existing.name_sort_key is None
                or existing.name_sort_key == compute_name_sort_key(existing.name)
            ):
                data = {**data, "name_sort_key": compute_name_sort_key(data["name"])}

        if "fs_name" in data:
            parts = compute_file_name_parts(data["fs_name"])
            data = {
                **data,
                "fs_name_no_tags": parts.no_tags,
                "fs_name_no_ext": parts.no_ext,
                "fs_extension": parts.extension,
            }

        try:
            updated = update_rom_with_scan_version_tracking(session, id, data, current)
        except IntegrityError as exc:
            if is_logical_source_conflict(exc):
                raise CatalogSourceConflict(
                    "ROM source identity already exists"
                ) from exc
            raise
        if current is not None:
            from handler.metadata.learning.mutations import retract_explicit_unmatch

            retract_explicit_unmatch(current, data, session)
        return updated

    @begin_session
    def update_manual_description(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        locale: str,
        description: str | None,
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        rom = session.scalar(
            select(Rom)
            .where(Rom.id == rom_id, Rom.updated_at == expected_updated_at)
            .with_for_update(of=Rom)
        )
        if rom is None:
            return None
        rom.manual_metadata = set_manual_description(
            rom.manual_metadata, locale, description
        )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        session.refresh(rom)
        return rom

    @begin_session
    def update_pc_component_manual_description(
        self,
        rom_id: int,
        component_id: int,
        expected_updated_at: datetime,
        locale: str,
        description: str | None,
        session: Session = None,  # type: ignore
    ) -> RomComponent | None:
        component = session.scalar(
            select(RomComponent)
            .options(selectinload(RomComponent.component_metadata))
            .where(
                RomComponent.id == component_id,
                RomComponent.rom_id == rom_id,
                RomComponent.kind.in_(
                    (
                        RomComponentKind.BASE,
                        RomComponentKind.UPDATE,
                        RomComponentKind.DLC,
                        RomComponentKind.HOTFIX,
                        RomComponentKind.LANGUAGE_PACK,
                        RomComponentKind.EXTRA,
                    )
                ),
                RomComponent.updated_at == expected_updated_at,
            )
            .with_for_update(of=RomComponent)
        )
        if component is None:
            return None
        metadata = component.component_metadata
        if metadata is None:
            metadata = RomComponentMetadata(component_id=component.id)
            component.component_metadata = metadata
        metadata.manual_metadata = set_manual_description(
            metadata.manual_metadata, locale, description
        )
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        session.refresh(component)
        return component

    @begin_session
    def apply_interactive_description_patch(self, *, session=None, **patch):
        from handler.database.description_state import (
            apply_interactive_description_patch,
        )

        return apply_interactive_description_patch(session=session, **patch)

    @begin_session
    def apply_description_patch(self, *, session=None, **patch):
        from handler.database.description_state import apply_description_patch

        return apply_description_patch(session=session, **patch)
