# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from .catalog_platform_fence import lock_catalog_rom_platform
from .catalog_rom_fence import (
    CatalogFenceUnavailable,
    lock_catalog_writer_relation,
    lock_catalog_writer_rom,
    lock_catalog_writer_roms,
)
from .catalog_source_fence import CatalogSourceConflict
from .catalog_source_mutation import (
    conversion_source_read_committed,
    lock_source_mutation,
)
from .rom_user_fence import (
    lock_main_sibling_update,
    lock_rom_user_update,
    sibling_read_committed,
)
from .roms_shared import *
from .roms_shared import _copy_scanned_columns


class RomQueryIndexesMixin:
    @begin_session
    def apply_pc_metadata_candidate(
        self,
        id: int,
        expected_updated_at: datetime,
        data: dict[str, Any],
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Apply a reviewed PC metadata candidate only at the expected version."""
        if {"fs_path", "fs_name", "fs_source_key"} & data.keys():
            raise ValueError("metadata_cannot_change_source_identity")
        new_platforms = (data["platform_id"],) if "platform_id" in data else ()
        if lock_catalog_rom_platform(session, id, new_platforms) is None:
            return None
        metadata_values = data.get("metadata")
        rom_values = {key: value for key, value in data.items() if key != "metadata"}
        if isinstance(metadata_values, dict):
            current_metadata = session.scalar(
                select(Rom.igdb_metadata).where(
                    and_(Rom.id == id, Rom.updated_at == expected_updated_at)
                )
            )
            if current_metadata is None:
                return None
            igdb_metadata = rom_values.get("igdb_metadata", current_metadata)
            merged_igdb_metadata = (
                dict(igdb_metadata) if isinstance(igdb_metadata, dict) else {}
            )
            merged_igdb_metadata.update(metadata_values)
            rom_values["igdb_metadata"] = merged_igdb_metadata
        result = session.execute(
            update(Rom)
            .where(and_(Rom.id == id, Rom.updated_at == expected_updated_at))
            .values(**rom_values)
            .execution_options(synchronize_session="evaluate")
        )
        if result.rowcount != 1:
            return None
        session.flush()
        session.expire_all()
        return session.query(Rom).filter_by(id=id).one()

    @begin_session
    def apply_pc_igdb_enrichment(
        self,
        id: int,
        expected_updated_at: datetime,
        data: dict[str, Any],
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Persist normalized IGDB data only while the scanned ROM is current."""
        igdb_metadata = data.get("igdb_metadata")
        if not isinstance(igdb_metadata, dict):
            return None
        values = {"igdb_metadata": igdb_metadata}
        for field in ("igdb_id", "name", "summary"):
            if field in data:
                values[field] = data[field]
        return self.apply_pc_metadata_candidate(
            id=id,
            expected_updated_at=expected_updated_at,
            data=values,
            session=session,
        )

    @begin_session
    @conversion_source_read_committed
    def convert_rom_to_folder(
        self,
        id: int,
        folder: str,
        file_path: str,
        expected_source: tuple[int, str, str, str],
        session: Session = None,  # type: ignore
    ) -> None:
        from sqlalchemy.orm import lazyload

        from utils.rom_source_key import rom_source_key

        lock_source_mutation(session, id, {"fs_name": folder})
        if lock_catalog_rom_platform(session, id) is None:
            raise CatalogFenceUnavailable("Conversion source is missing")
        current = session.scalar(
            select(Rom)
            .where(Rom.id == id)
            .options(lazyload("*"))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if (
            current is None
            or (
                current.platform_id,
                current.fs_path,
                current.fs_name,
                current.fs_source_key,
            )
            != expected_source
        ):
            raise CatalogFenceUnavailable("Conversion source changed")
        new_key = rom_source_key(current.fs_path, folder)
        owner = session.scalar(
            select(Rom.id).where(
                Rom.platform_id == current.platform_id,
                Rom.fs_source_key == new_key,
                Rom.id != id,
            )
        )
        if owner is not None:
            raise CatalogSourceConflict("Conversion destination is already owned")
        parts = compute_file_name_parts(folder)
        session.execute(
            update(Rom)
            .where(Rom.id == id)
            .values(
                fs_name=folder,
                fs_source_key=new_key,
                fs_name_no_tags=parts.no_tags,
                fs_name_no_ext=parts.no_ext,
                fs_extension=parts.extension,
            )
        )
        session.execute(
            update(RomFile).where(RomFile.rom_id == id).values(file_path=file_path)
        )

    @begin_session
    def delete_rom(
        self,
        id: int,
        session: Session = None,  # type: ignore
    ) -> None:
        if lock_catalog_rom_platform(session, id) is None:
            return
        session.execute(
            delete(Rom)
            .where(Rom.id == id)
            .execution_options(synchronize_session="evaluate")
        )

    @begin_session
    def get_missing_rom_ids(
        self,
        platform_id: int,
        session: Session = None,  # type: ignore
    ) -> set[int]:
        """Return the ids of a platform's ROMs currently flagged missing."""
        return set(
            session.scalars(
                select(Rom.id).where(
                    and_(
                        Rom.platform_id == platform_id,
                        Rom.missing_from_fs.is_(True),
                    )
                )
            ).all()
        )

    @begin_session
    def bulk_mark_present(
        self,
        platform_id: int,
        rom_ids: list[int],
        session: Session = None,  # type: ignore
    ) -> None:
        """Bulk set missing_from_fs=False for a list of ROM IDs.

        Only rows that actually flip are written, so a re-scan of an
        unchanged platform issues no updates and leaves `updated_at`
        untouched, keeping it a usable incremental signal.
        """
        if not rom_ids:
            return

        for i in range(0, len(rom_ids), 1000):
            chunk = rom_ids[i : i + 1000]
            session.execute(
                update(Rom)
                .where(
                    and_(
                        Rom.platform_id == platform_id,
                        Rom.id.in_(chunk),
                        Rom.missing_from_fs.is_(True),
                    )
                )
                .values(missing_from_fs=False)
                .execution_options(synchronize_session="evaluate")
            )

    @begin_session
    def mark_missing_roms(
        self,
        platform_id: int,
        fs_roms_to_keep: list[str],
        session: Session = None,  # type: ignore
        *,
        filesystem_identities: set[tuple[str, str]] | None = None,
    ) -> Sequence[Rom]:
        """Sync `missing_from_fs` for a platform against the keep-list.

        Reads the rows once and writes only those whose state actually
        changes, so a re-scan of an unchanged platform issues no updates.
        """
        keep_set = set(fs_roms_to_keep)
        rows = session.execute(
            select(Rom.id, Rom.fs_name, Rom.fs_path, Rom.missing_from_fs).where(
                Rom.platform_id == platform_id
            )
        ).all()

        flips: dict[bool, list[int]] = {True: [], False: []}
        for rom_id, fs_name, fs_path, was_missing in rows:
            is_missing = (
                (fs_path, fs_name) not in filesystem_identities
                if filesystem_identities is not None
                else fs_name not in keep_set
            )
            if is_missing != was_missing:
                flips[is_missing].append(rom_id)

        for desired, ids in flips.items():
            for i in range(0, len(ids), 1000):
                session.execute(
                    update(Rom)
                    .where(Rom.id.in_(ids[i : i + 1000]))
                    .values(missing_from_fs=desired)
                    .execution_options(synchronize_session="evaluate")
                )

        return (
            session.scalars(
                select(Rom)
                .options(load_only(Rom.id, Rom.fs_name))
                .where(
                    and_(
                        Rom.platform_id == platform_id,
                        Rom.missing_from_fs.is_(True),
                    )
                )
                .order_by(Rom.fs_name.asc())
            )
            .unique()
            .all()
        )

    @begin_session
    def add_rom_user(
        self,
        rom_id: int,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> RomUser:
        lock_catalog_writer_rom(session, rom_id)
        rom_user = session.merge(RomUser(rom_id=rom_id, user_id=user_id))
        session.flush()
        return rom_user

    @begin_session
    def get_rom_user(
        self,
        rom_id: int,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> RomUser | None:
        return session.scalar(
            select(RomUser).filter_by(rom_id=rom_id, user_id=user_id).limit(1)
        )

    @begin_session
    def get_rom_user_by_id(
        self,
        id: int,
        session: Session = None,  # type: ignore
    ) -> RomUser | None:
        return session.scalar(select(RomUser).filter_by(id=id).limit(1))

    @begin_session
    @sibling_read_committed
    def update_rom_user(
        self,
        id: int,
        data: dict,
        session: Session = None,  # type: ignore
    ) -> RomUser | None:
        is_main = data.get("is_main_sibling", False)
        if is_main:
            sibling_scope = lock_main_sibling_update(session, id, data)
            if sibling_scope is None:
                return None
        else:
            resolved = lock_rom_user_update(session, id, data)
            if resolved is None:
                return None

        session.execute(
            update(RomUser)
            .where(RomUser.id == id)
            .values(**data)
            .execution_options(synchronize_session="evaluate")
        )

        rom_user = session.query(RomUser).filter_by(id=id).one_or_none()
        if not rom_user:
            return None

        if not data.get("is_main_sibling", False):
            return rom_user

        user_id, sibling_ids = sibling_scope

        session.execute(
            update(RomUser)
            .where(
                and_(
                    RomUser.rom_id.in_(sibling_ids),
                    RomUser.user_id == user_id,
                )
            )
            .values(is_main_sibling=False)
        )

        return rom_user

    @begin_session
    def add_rom_file(
        self,
        rom_file: RomFile,
        session: Session = None,  # type: ignore
    ) -> RomFile:
        from sqlalchemy import inspect
        from sqlalchemy.orm.attributes import NO_VALUE

        from handler.scan_folder_write_guard import check_folder_write

        check_folder_write(session)
        owners = set()
        if rom_file.rom_id is not None:
            owners.add(rom_file.rom_id)
        related = inspect(rom_file).attrs.rom.loaded_value
        if related is not NO_VALUE and related is not None:
            if related.id is None:
                raise CatalogFenceUnavailable(
                    "ROM relationship has no persistent owner"
                )
            owners.add(related.id)
        if rom_file.id is None:
            lock_catalog_writer_roms(session, owners)
        else:
            old_owner = lock_catalog_writer_relation(
                session,
                relation_table=RomFile.__table__,
                key_column=RomFile.__table__.c.id,
                owner_column=RomFile.__table__.c.rom_id,
                relation_key=rom_file.id,
                new_owner_ids=owners,
            )
            if old_owner is None:
                raise CatalogFenceUnavailable("ROM file identity is absent")
        merged = session.merge(rom_file)
        session.flush()
        return merged

    def _apply_scanned_rom_file(
        self,
        row: RomFile,
        scanned: RomFile,
        rom_id: int,
    ) -> str | None:
        """Copy a scanned file onto its row, with its track metadata.

        Returns the cover path this update orphaned, if any.
        """
        _copy_scanned_columns(scanned, row, ROM_FILE_SCANNED_COLUMNS, RomFile)

        if row.missing_from_fs:
            row.missing_from_fs = False

        scanned_meta = scanned.track_meta
        if scanned_meta is None:
            orphaned = row.track_meta.cover_path if row.track_meta else None
            row.track_meta = None
            return orphaned

        meta = row.track_meta
        if meta is None:
            meta = TrackMeta(rom_id=rom_id)
            row.track_meta = meta

        meta.rom_id = rom_id
        # The scanner only flags whether a cover exists
        _copy_scanned_columns(
            scanned_meta,
            meta,
            TRACK_META_SCANNED_COLUMNS,
            TrackMeta,
            keep_when_unset=frozenset({"cover_path"}),
        )

        return None
