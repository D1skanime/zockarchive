# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from . import catalog_visibility
from .roms_shared import *
from .roms_shared import (
    _FILTER_VALUES_SELECT,
    ROM_FILTERS_CACHE_VERSION_KEY,
    _cache_value_to_str,
    _filter_values_cache_keys_key,
    _filter_values_cache_version,
    _filter_values_redis_key,
    _store_versioned_cache,
)


class RomFileMediaMixin:
    @begin_session
    @with_details
    def get_rom_by_hash(
        self,
        crc_hash: str | None = None,
        md5_hash: str | None = None,
        sha1_hash: str | None = None,
        ra_hash: str | None = None,
        *,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """
        Get a ROM by calculated hash value.

        Returns the first ROM that matches any of the provided hash values.
        """
        # Build filters for non-nil IDs
        filters = [
            column == value
            for value, column in [
                (crc_hash, Rom.crc_hash),
                (md5_hash, Rom.md5_hash),
                (sha1_hash, Rom.sha1_hash),
                (ra_hash, Rom.ra_hash),
                (crc_hash, RomFile.crc_hash),
                (md5_hash, RomFile.md5_hash),
                (sha1_hash, RomFile.sha1_hash),
                (ra_hash, RomFile.ra_hash),
            ]
            if value is not None
        ]

        if not filters:
            return None

        # Return the first ROM matching any of the provided hash values
        return session.scalar(query.outerjoin(Rom.files).filter(or_(*filters)).limit(1))

    @begin_session
    def reconnect_legacy_catalog(
        self,
        platform_id: int,
        rom_ids: frozenset[int],
        rom_file_ids: frozenset[int],
        *,
        session: Session = None,  # type: ignore
    ) -> tuple[int, int]:
        roms = list(
            session.scalars(
                select(Rom)
                .where(Rom.platform_id == platform_id)
                .order_by(Rom.id)
                .with_for_update(of=Rom)
            ).all()
        )
        platform_rom_ids = frozenset(rom.id for rom in roms)
        if not rom_ids.issubset(platform_rom_ids):
            raise ValueError("legacy ROM selection is outside the locked platform")
        files = (
            list(
                session.scalars(
                    select(RomFile)
                    .where(RomFile.rom_id.in_(platform_rom_ids))
                    .order_by(RomFile.id)
                    .with_for_update(of=RomFile)
                ).all()
            )
            if platform_rom_ids
            else []
        )
        files_by_id = {rom_file.id: rom_file for rom_file in files}
        if not rom_file_ids.issubset(files_by_id):
            raise ValueError("legacy ROM file selection is outside the locked platform")
        if any(files_by_id[file_id].rom_id not in rom_ids for file_id in rom_file_ids):
            raise ValueError("legacy ROM file selection has an unselected parent")

        if rom_ids:
            session.execute(
                update(Rom)
                .where(Rom.id.in_(rom_ids))
                .values(missing_from_fs=False)
                .execution_options(synchronize_session=False)
            )
        if rom_file_ids:
            session.execute(
                update(RomFile)
                .where(RomFile.id.in_(rom_file_ids))
                .values(missing_from_fs=False)
                .execution_options(synchronize_session=False)
            )
        return len(rom_ids), len(roms) - len(rom_ids)

    @begin_session
    def get_matching_missing_rom(
        self,
        platform_id: int,
        crc_hash: str | None = None,
        md5_hash: str | None = None,
        sha1_hash: str | None = None,
        *,
        logical_path: str | None = None,
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Return one exact logical or complete-hash match, never a first match."""
        missing = list(
            session.scalars(
                select(Rom)
                .where(
                    Rom.platform_id == platform_id,
                    Rom.missing_from_fs.is_(True),
                )
                .order_by(Rom.id)
            ).all()
        )
        if logical_path is not None:
            normalized = normalize_catalog_logical_path(logical_path)
            logical_matches = [
                row
                for row in missing
                if normalize_catalog_logical_path(f"{row.fs_path}/{row.fs_name}")
                == normalized
            ]
            if len(logical_matches) == 1:
                return logical_matches[0]
            if logical_matches:
                return None

        if not (crc_hash and md5_hash and sha1_hash):
            return None
        hash_matches = [
            row
            for row in missing
            if (
                row.crc_hash == crc_hash
                and row.md5_hash == md5_hash
                and row.sha1_hash == sha1_hash
            )
        ]
        return hash_matches[0] if len(hash_matches) == 1 else None

    def _collect_filter_values(
        self,
        session: Session,
        statement: Select,
    ) -> dict:
        genres = set()
        franchises = set()
        collections = set()
        companies = set()
        game_modes = set()
        age_ratings = set()
        player_counts = set()
        regions = set()
        languages = set()
        tags = set()
        genre_ids = set()
        theme_ids = set()
        platforms = set()

        for row in session.execute(statement):
            g, f, cl, co, gm, ar, pc, rg, lg, tg, pid, igdb_metadata = row
            if g:
                genres.update(g)
            if f:
                franchises.update(f)
            if cl:
                collections.update(cl)
            if co:
                companies.update(co)
            if gm:
                game_modes.update(gm)
            if ar:
                age_ratings.update(ar)
            if pc:
                player_counts.add(pc)
            if rg:
                regions.update(rg)
            if lg:
                languages.update(lg)
            if tg:
                tags.update(tg)
            if isinstance(igdb_metadata, dict):
                genre_ids.update(
                    value
                    for value in igdb_metadata.get("genre_ids", [])
                    if isinstance(value, str)
                )
                theme_ids.update(
                    value
                    for value in igdb_metadata.get("theme_ids", [])
                    if isinstance(value, str)
                )
            platforms.add(pid)

        return {
            "genres": sorted(genres),
            "franchises": sorted(franchises),
            "collections": sorted(collections),
            "companies": sorted(companies),
            "game_modes": sorted(game_modes),
            "age_ratings": sorted(age_ratings),
            "player_counts": sorted(player_counts),
            "regions": sorted(regions),
            "languages": sorted(languages),
            "tags": sorted(tags),
            "genre_ids": sorted(genre_ids),
            "theme_ids": sorted(theme_ids),
            "platforms": sorted(platforms),
        }

    def invalidate_filter_values_cache(self) -> None:
        old_version = str(int(sync_cache.incr(ROM_FILTERS_CACHE_VERSION_KEY)) - 1)
        old_keys_set = _filter_values_cache_keys_key(old_version)
        old_cache_keys = [
            key
            for raw_key in sync_cache.smembers(old_keys_set)
            if (key := _cache_value_to_str(raw_key)) is not None
        ]
        if old_cache_keys:
            sync_cache.delete(*old_cache_keys)
        sync_cache.delete(old_keys_set)

    @begin_session
    def with_filter_values(
        self,
        query: Query,
        *,
        cache_key: str | None = None,
        session: Session = None,  # type: ignore
    ) -> dict:
        """
        Returns the list of filters given the current subset of ROMs in the query
        """
        redis_key: str | None = None
        version: str | None = None
        if cache_key and catalog_visibility.public_catalog_is_unrestricted():
            version = _filter_values_cache_version()
            redis_key = _filter_values_redis_key(cache_key, version)
            cached = sync_cache.get(redis_key)
            if cached is not None:
                return json.loads(cached)

        ids_subq = query.order_by(None).with_only_columns(Rom.id).scalar_subquery()  # type: ignore

        statement = _FILTER_VALUES_SELECT.join(Rom, Rom.id == RomFacets.rom_id).where(
            RomFacets.rom_id.in_(ids_subq)
        )

        result = self._collect_filter_values(session, statement)
        if redis_key is not None and version is not None:
            _store_versioned_cache(redis_key, version, result)
        return result

    @begin_session
    def get_rom_filters(
        self,
        session: Session = None,  # type: ignore
    ) -> dict:
        """
        Returns all filter values across all ROM metadata
        """
        return self._collect_filter_values(
            session,
            _FILTER_VALUES_SELECT.join(Rom, Rom.id == RomFacets.rom_id).where(
                catalog_visibility.public_catalog_predicate()
            ),
        )
