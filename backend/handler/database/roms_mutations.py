# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from . import catalog_visibility
from .catalog_rom_fence import (
    CatalogFenceUnavailable,
    lock_catalog_writer_relation,
    lock_catalog_writer_rom,
)
from .catalog_track_fence import lock_track_owners
from .roms_shared import *
from .roms_shared import _rom_file_content_key
from .roms_source_file_paths import previous_relative_path


class RomMutationMixin:
    @begin_session
    def sync_rom_files(
        self,
        rom_id: int,
        scanned_files: Sequence[RomFile],
        session: Session = None,  # type: ignore
    ) -> SyncedRomFiles:
        """Reconcile a ROM's file rows against a fresh scan, preserving row ids.

        Rows are matched by path first, then by content hash, so a file renamed
        or moved inside the ROM keeps its id, its `created_at` and its track
        metadata instead of being deleted and re-inserted. Rows left unmatched
        are deleted, and only columns that actually changed are written, so
        re-scanning an unchanged ROM issues no updates.

        Returns the persisted rows in scan order, plus the soundtrack covers
        left behind by dropped track metadata for the caller to unlink.
        """
        lock_catalog_writer_rom(session, rom_id)
        existing = (
            session.scalars(
                select(RomFile)
                .options(selectinload(RomFile.track_meta))
                .filter_by(rom_id=rom_id)
            )
            .unique()
            .all()
        )

        unmatched = {row.id: row for row in existing}
        by_path = {(row.file_path, row.file_name): row for row in existing}
        owner = session.get(Rom, rom_id)

        pairs: list[tuple[RomFile, RomFile | None]] = []
        unpaired_indexes: list[int] = []

        for scanned in scanned_files:
            row = by_path.get((scanned.file_path, scanned.file_name))
            if row is None and owner is not None:
                previous = previous_relative_path(owner.fs_path, scanned.file_path)
                row = by_path.get((previous, scanned.file_name))
            if row is not None and row.id in unmatched:
                del unmatched[row.id]
                pairs.append((scanned, row))
            else:
                unpaired_indexes.append(len(pairs))
                pairs.append((scanned, None))

        if unpaired_indexes and unmatched:
            # Identical copies map to the same content key, so keep only keys
            # that identify a single row rather than pairing them arbitrarily.
            by_content: dict[tuple[str, str, str], RomFile | None] = {}
            for row in unmatched.values():
                key = _rom_file_content_key(row)
                if key is not None:
                    by_content[key] = None if key in by_content else row

            for index in unpaired_indexes:
                scanned, _ = pairs[index]
                key = _rom_file_content_key(scanned)
                if key is None:
                    continue
                row = by_content.get(key)
                if row is None:
                    continue
                del unmatched[row.id]
                by_content[key] = None
                pairs[index] = (scanned, row)

        saved: list[RomFile] = []
        orphaned_cover_paths: list[str] = []
        for scanned, row in pairs:
            if row is None:
                row = RomFile(rom_id=rom_id)
                session.add(row)
            orphaned = self._apply_scanned_rom_file(row, scanned, rom_id)
            if orphaned:
                orphaned_cover_paths.append(orphaned)
            saved.append(row)

        if unmatched:
            # Deleting a row cascades its track metadata, so its cover would
            # otherwise be left on disk with nothing pointing at it.
            orphaned_cover_paths.extend(
                row.track_meta.cover_path
                for row in unmatched.values()
                if row.track_meta and row.track_meta.cover_path
            )
            session.execute(
                delete(RomFile)
                .where(RomFile.id.in_(list(unmatched)))
                .execution_options(synchronize_session="evaluate")
            )

        session.flush()
        return SyncedRomFiles(files=saved, orphaned_cover_paths=orphaned_cover_paths)

    @begin_session
    def sync_rom_components(
        self,
        rom_id: int,
        scanned_components: Sequence[RomComponent],
        session: Session = None,  # type: ignore
    ) -> SyncedRomComponents:
        """Reconcile read-only PC component manifests without replacing stable rows."""
        lock_catalog_writer_rom(session, rom_id)
        existing = (
            session.scalars(
                select(RomComponent)
                .options(
                    selectinload(RomComponent.manifest_members),
                    selectinload(RomComponent.local_media),
                )
                .where(RomComponent.rom_id == rom_id)
            )
            .unique()
            .all()
        )
        unmatched = {component.relative_path: component for component in existing}
        saved: list[RomComponent] = []
        scanned_evidence = {
            component.relative_path: {
                member.relative_path: member.sha256
                for member in component.manifest_members
            }
            for component in scanned_components
        }
        orphaned_owned_paths: list[str] = []
        rom = session.get(Rom, rom_id)
        for component in existing:
            expected_members = scanned_evidence.get(component.relative_path, {})
            for media in list(component.local_media):
                if (
                    expected_members.get(media.source_relative_path)
                    == media.source_sha256
                ):
                    continue
                orphaned_owned_paths.append(media.owned_path)
                if (
                    media.role == RomComponentLocalMediaRole.COVER
                    and rom is not None
                    and rom.path_cover_l == media.owned_path
                ):
                    if rom.path_cover_s:
                        orphaned_owned_paths.append(rom.path_cover_s)
                    rom.path_cover_l = None
                    rom.path_cover_s = None
                session.delete(media)

        for scanned_component in scanned_components:
            component = unmatched.pop(scanned_component.relative_path, None)
            if component is None:
                component = RomComponent(
                    rom_id=rom_id,
                    relative_path=scanned_component.relative_path,
                    kind=scanned_component.kind,
                    download_readiness=(
                        scanned_component.download_readiness
                        or DownloadReadiness.UNKNOWN
                    ),
                    manifest_members=[
                        RomComponentManifestMember(
                            relative_path=member.relative_path,
                            size_bytes=member.size_bytes,
                            sha256=member.sha256,
                            detected_download_category=(
                                member.detected_download_category
                                or DownloadCategory.UNASSIGNED
                            ),
                            download_classification=(
                                member.download_classification
                                or DownloadMemberClassification.UNASSIGNED
                            ),
                        )
                        for member in scanned_component.manifest_members
                    ],
                )
                session.add(component)
                saved.append(component)
                continue
            elif component.kind != scanned_component.kind:
                component.kind = scanned_component.kind
            component.download_readiness = (
                scanned_component.download_readiness or DownloadReadiness.UNKNOWN
            )

            unmatched_members = {
                member.relative_path: member for member in component.manifest_members
            }
            for scanned_member in scanned_component.manifest_members:
                member = unmatched_members.pop(scanned_member.relative_path, None)
                if member is None:
                    session.add(
                        RomComponentManifestMember(
                            component_id=component.id,
                            relative_path=scanned_member.relative_path,
                            size_bytes=scanned_member.size_bytes,
                            sha256=scanned_member.sha256,
                            detected_download_category=(
                                scanned_member.detected_download_category
                                or DownloadCategory.UNASSIGNED
                            ),
                            download_classification=(
                                scanned_member.download_classification
                                or DownloadMemberClassification.UNASSIGNED
                            ),
                        )
                    )
                else:
                    member.missing_from_fs = False
                    member.detected_download_category = (
                        scanned_member.detected_download_category
                        or DownloadCategory.UNASSIGNED
                    )
                    member.download_classification = (
                        scanned_member.download_classification
                        or DownloadMemberClassification.UNASSIGNED
                    )
                    if (
                        member.size_bytes != scanned_member.size_bytes
                        or member.sha256 != scanned_member.sha256
                    ):
                        member.size_bytes = scanned_member.size_bytes
                        member.sha256 = scanned_member.sha256

            missing_members = list(unmatched_members.values())
            referenced_member_ids = set(
                session.scalars(
                    select(DownloadManifestMember.manifest_member_id).where(
                        DownloadManifestMember.manifest_member_id.in_(
                            member.id for member in missing_members
                        )
                    )
                )
            )
            for member in missing_members:
                if member.id in referenced_member_ids:
                    member.missing_from_fs = True
                else:
                    session.delete(member)
            saved.append(component)

        for component in unmatched.values():
            session.delete(component)

        session.flush()
        for component in saved:
            session.refresh(
                component,
                attribute_names=[
                    "manifest_members",
                    "component_metadata",
                    "local_media",
                ],
            )
        return SyncedRomComponents(saved, list(dict.fromkeys(orphaned_owned_paths)))

    @begin_session
    def get_rom_file_by_id(
        self,
        id: int,
        session: Session = None,  # type: ignore
    ) -> RomFile | None:
        return session.scalar(
            select(RomFile)
            .options(selectinload(RomFile.track_meta))
            .filter_by(id=id)
            .limit(1)
        )

    @begin_session
    def get_rom_files_by_ids(
        self,
        ids: Sequence[int],
        session: Session = None,  # type: ignore
        *,
        public_only: bool = False,
    ) -> Sequence[RomFile]:
        if not ids:
            return []
        query = (
            select(RomFile)
            .options(
                selectinload(RomFile.track_meta),
                joinedload(RomFile.rom).load_only(Rom.platform_id),
            )
            .where(RomFile.id.in_(ids))
        )
        if public_only:
            query = query.where(
                RomFile.rom.has(catalog_visibility.public_catalog_predicate())
            )
        return session.scalars(query).unique().all()

    @begin_session
    def get_rom_file_by_path(
        self,
        rom_id: int,
        file_path: str,
        file_name: str,
        session: Session = None,  # type: ignore
    ) -> RomFile | None:
        return session.scalar(
            select(RomFile)
            .options(selectinload(RomFile.track_meta))
            .filter_by(rom_id=rom_id, file_path=file_path, file_name=file_name)
            .limit(1)
        )

    @begin_session
    def get_rom_files_by_category(
        self,
        rom_id: int,
        category: RomFileCategory,
        session: Session = None,  # type: ignore
    ) -> Sequence[RomFile]:
        """Return the ROM's files for a single category, ordered by file_name."""
        return (
            session.scalars(
                select(RomFile)
                .options(selectinload(RomFile.track_meta))
                .filter_by(rom_id=rom_id, category=category)
                .order_by(RomFile.file_name.asc())
            )
            .unique()
            .all()
        )

    @begin_session
    def rom_files_for_rom_id(
        self,
        rom_id: int,
        session: Session = None,  # type: ignore
    ) -> list[RomFile]:
        """Fetch a ROM's files on demand, with the `RomFile.rom` backref loaded."""
        return list(
            session.scalars(
                select(RomFile)
                .filter_by(rom_id=rom_id)
                .options(joinedload(RomFile.rom).load_only(Rom.fs_path, Rom.fs_name))
            )
            .unique()
            .all()
        )

    @begin_session
    def update_rom_file(
        self,
        id: int,
        data: dict,
        session: Session = None,  # type: ignore
    ) -> RomFile | None:
        from handler.scan_folder_write_guard import check_folder_write

        check_folder_write(session)
        owners = (data["rom_id"],) if "rom_id" in data else ()
        owner = lock_catalog_writer_relation(
            session,
            relation_table=RomFile.__table__,
            key_column=RomFile.__table__.c.id,
            owner_column=RomFile.__table__.c.rom_id,
            relation_key=id,
            new_owner_ids=owners,
        )
        if owner is None:
            return None
        session.execute(
            update(RomFile)
            .where(RomFile.id == id)
            .values(**data)
            .execution_options(synchronize_session="evaluate")
        )

        return session.query(RomFile).filter_by(id=id).one_or_none()

    @begin_session
    def upsert_track_meta(
        self,
        rom_file_id: int,
        rom_id: int,
        values: dict,
        session: Session = None,  # type: ignore
    ) -> TrackMeta:
        from handler.scan_folder_write_guard import check_folder_write

        check_folder_write(session)
        if {"rom_id", "rom_file_id"} & values.keys():
            raise CatalogFenceUnavailable(
                "Track ownership cannot be changed by metadata"
            )
        if lock_track_owners(session, rom_file_id, rom_id) is None:
            raise CatalogFenceUnavailable("Track file is missing")
        existing = session.get(TrackMeta, rom_file_id, populate_existing=True)
        if existing:
            for key, val in values.items():
                setattr(existing, key, val)
            session.flush()
            return existing

        track = TrackMeta(rom_file_id=rom_file_id, rom_id=rom_id, **values)
        session.add(track)
        session.flush()
        return track

    @begin_session
    def delete_track_meta(
        self,
        rom_file_id: int,
        session: Session = None,  # type: ignore
    ) -> None:
        from handler.scan_folder_write_guard import check_folder_write

        check_folder_write(session)
        if lock_track_owners(session, rom_file_id) is None:
            return
        session.execute(delete(TrackMeta).where(TrackMeta.rom_file_id == rom_file_id))

    # ----------------------------------------------------------------- music

    def _music_where(
        self,
        *,
        hidden_platform_ids: Sequence[int] | None,
        hidden_rom_ids: Sequence[int] | None,
        search: str | None = None,
        artist: str | None = None,
        album: str | None = None,
        genre: str | None = None,
        platform_ids: Sequence[int] | None = None,
        rom_id: int | None = None,
        year: int | None = None,
        min_duration: float | None = None,
        max_duration: float | None = None,
        exclude_field: str | None = None,
    ) -> list[Any]:
        clauses: list[Any] = []
        if hidden_platform_ids:
            clauses.append(Rom.platform_id.not_in(hidden_platform_ids))
        if hidden_rom_ids:
            clauses.append(Rom.id.not_in(hidden_rom_ids))
        if rom_id is not None:
            clauses.append(Rom.id == rom_id)
        if search:
            like = f"%{escape_like(search.lower())}%"
            clauses.append(
                or_(
                    func.lower(TrackMeta.title).like(like, escape=LIKE_ESCAPE_CHAR),
                    func.lower(TrackMeta.artist).like(like, escape=LIKE_ESCAPE_CHAR),
                    func.lower(TrackMeta.album).like(like, escape=LIKE_ESCAPE_CHAR),
                )
            )
        if artist and exclude_field != "artist":
            clauses.append(func.lower(TrackMeta.artist) == artist.lower())
        if album and exclude_field != "album":
            clauses.append(func.lower(TrackMeta.album) == album.lower())
        if genre and exclude_field != "genre":
            clauses.append(func.lower(TrackMeta.genre) == genre.lower())
        if platform_ids:
            clauses.append(Rom.platform_id.in_(platform_ids))
        if year is not None and exclude_field != "year":
            clauses.append(TrackMeta.year == year)
        if min_duration is not None:
            clauses.append(TrackMeta.duration_seconds >= min_duration)
        if max_duration is not None:
            clauses.append(TrackMeta.duration_seconds <= max_duration)
        return clauses
