# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from .catalog_rom_fence import lock_catalog_writer_relation, lock_catalog_writer_rom
from .roms_shared import *
from .save_backup_write_fence import lock_backup_write


class RomFileSyncMixin:
    @begin_session
    def get_music_tracks(
        self,
        *,
        hidden_platform_ids: Sequence[int] | None = None,
        hidden_rom_ids: Sequence[int] | None = None,
        search: str | None = None,
        artist: str | None = None,
        album: str | None = None,
        genre: str | None = None,
        platform_ids: Sequence[int] | None = None,
        rom_id: int | None = None,
        year: int | None = None,
        min_duration: float | None = None,
        max_duration: float | None = None,
        order_by: str = "title",
        order_dir: str = "asc",
        limit: int = 50,
        offset: int = 0,
        is_favorite_user_id: int | None = None,
        only_favorites: bool = False,
        playlist_id: int | None = None,
        session: Session = None,  # type: ignore
    ) -> tuple[Sequence[Any], int]:
        if only_favorites and is_favorite_user_id is None:
            return [], 0
        where = self._music_where(
            hidden_platform_ids=hidden_platform_ids,
            hidden_rom_ids=hidden_rom_ids,
            search=search,
            artist=artist,
            album=album,
            genre=genre,
            platform_ids=platform_ids,
            rom_id=rom_id,
            year=year,
            min_duration=min_duration,
            max_duration=max_duration,
        )
        is_favorite_col = (
            MusicFavoriteTrack.user_id.is_not(None)
            if is_favorite_user_id is not None
            else false()
        )
        base = (
            select(
                TrackMeta.rom_file_id,
                TrackMeta.rom_id,
                TrackMeta.title,
                TrackMeta.artist,
                TrackMeta.album,
                TrackMeta.genre,
                TrackMeta.year,
                TrackMeta.track,
                TrackMeta.disc,
                TrackMeta.duration_seconds,
                TrackMeta.has_embedded_cover,
                TrackMeta.cover_path,
                RomFile.file_name.label("file_name"),
                is_favorite_col.label("is_favorite"),
                Rom.name.label("game_name"),
                Rom.path_cover_l.label("path_cover_l"),
                Platform.id.label("platform_id"),
                Platform.slug.label("platform_slug"),
                Platform.name.label("platform_name"),
            )
            .select_from(TrackMeta)
            .join(RomFile, TrackMeta.rom_file_id == RomFile.id)
            .join(Rom, TrackMeta.rom_id == Rom.id)
            .join(Platform, Rom.platform_id == Platform.id)
        )
        if is_favorite_user_id is not None:
            favorite_on = and_(
                MusicFavoriteTrack.user_id == is_favorite_user_id,
                MusicFavoriteTrack.rom_file_id == TrackMeta.rom_file_id,
            )
            base = (
                base.join(MusicFavoriteTrack, favorite_on)
                if only_favorites
                else base.outerjoin(MusicFavoriteTrack, favorite_on)
            )
        if playlist_id is not None:
            base = base.join(
                MusicPlaylistTrack,
                and_(
                    MusicPlaylistTrack.playlist_id == playlist_id,
                    MusicPlaylistTrack.rom_file_id == TrackMeta.rom_file_id,
                ),
            )
        base = base.where(*where)
        total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
        order_map = {
            "title": TrackMeta.title,
            "artist": TrackMeta.artist,
            "album": TrackMeta.album,
            "year": TrackMeta.year,
            "duration": TrackMeta.duration_seconds,
            "platform": Platform.name,
            "added": RomFile.created_at,
        }
        if playlist_id is not None:
            order_map["position"] = MusicPlaylistTrack.position
        col = order_map.get(order_by, TrackMeta.title)
        direction = col.desc() if order_dir == "desc" else col.asc()
        rows = session.execute(
            base.order_by(col.is_(None), direction, TrackMeta.rom_file_id)
            .limit(limit)
            .offset(offset)
        ).all()
        return rows, total

    @begin_session
    def get_music_facet(
        self,
        *,
        field: str,
        hidden_platform_ids: Sequence[int] | None = None,
        hidden_rom_ids: Sequence[int] | None = None,
        search: str | None = None,
        artist: str | None = None,
        album: str | None = None,
        genre: str | None = None,
        platform_ids: Sequence[int] | None = None,
        year: int | None = None,
        min_duration: float | None = None,
        max_duration: float | None = None,
        order_by: str = "count",
        order_dir: str = "desc",
        limit: int = 50,
        offset: int = 0,
        session: Session = None,  # type: ignore
    ) -> tuple[Sequence[Any], int]:
        facet_columns = {
            "artists": (TrackMeta.artist, "artist"),
            "albums": (TrackMeta.album, "album"),
            "genres": (TrackMeta.genre, "genre"),
            "years": (TrackMeta.year, "year"),
        }
        col, own = facet_columns[field]
        where = self._music_where(
            hidden_platform_ids=hidden_platform_ids,
            hidden_rom_ids=hidden_rom_ids,
            artist=artist,
            album=album,
            genre=genre,
            platform_ids=platform_ids,
            year=year,
            min_duration=min_duration,
            max_duration=max_duration,
            exclude_field=own,
        )
        where.append(col.is_not(None))
        if field != "years":
            where.append(func.length(func.trim(col)) > 0)
        if search:
            target = cast(col, String) if field == "years" else col
            where.append(
                func.lower(target).like(
                    f"%{escape_like(search.lower())}%", escape=LIKE_ESCAPE_CHAR
                )
            )
        count_col = func.count().label("count")
        base = (
            select(col.label("value"), count_col)
            .select_from(TrackMeta)
            .join(RomFile, TrackMeta.rom_file_id == RomFile.id)
            .join(Rom, TrackMeta.rom_id == Rom.id)
            .join(Platform, Rom.platform_id == Platform.id)
            .where(*where)
            .group_by(col)
        )
        total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
        if order_by == "value":
            primary = col.asc() if order_dir != "desc" else col.desc()
        else:
            primary = count_col.asc() if order_dir == "asc" else count_col.desc()
        rows = session.execute(
            base.order_by(primary, col.asc()).limit(limit).offset(offset)
        ).all()
        return rows, total

    @begin_session
    def delete_rom_file(
        self,
        id: int,
        session: Session = None,  # type: ignore
    ) -> None:
        from handler.scan_folder_write_guard import check_folder_write

        check_folder_write(session)
        owner = lock_catalog_writer_relation(
            session,
            relation_table=RomFile.__table__,
            key_column=RomFile.__table__.c.id,
            owner_column=RomFile.__table__.c.rom_id,
            relation_key=id,
        )
        if owner is None:
            return
        session.execute(
            delete(RomFile)
            .where(RomFile.id == id)
            .execution_options(synchronize_session="evaluate")
        )

    # Note management methods
    @begin_session
    def get_rom_notes(
        self,
        rom_id: int,
        user_id: int,
        public_only: bool = False,
        search: str | None = "",
        tags: list[str] | None = None,
        only_fields: Sequence[QueryableAttribute] | None = None,
        session: Session = None,  # type: ignore
    ) -> Sequence[RomNote]:
        query = session.query(RomNote).filter(RomNote.rom_id == rom_id)

        if public_only:
            query = query.filter(RomNote.is_public)
        else:
            # Include user's own notes (private + public) and public notes from others
            query = query.filter(or_(RomNote.user_id == user_id, RomNote.is_public))

        if search:
            query = query.filter(
                or_(RomNote.title.contains(search), RomNote.content.contains(search))
            )

        if tags:
            for tag in tags:
                query = query.filter(
                    json_array_contains_value(RomNote.tags, tag, session=session)
                )

        if only_fields:
            query = query.options(load_only(*only_fields))

        return query.order_by(RomNote.updated_at.desc()).all()

    @begin_session
    def create_rom_note(
        self,
        rom_id: int,
        user_id: int,
        title: str,
        content: str = "",
        is_public: bool = False,
        tags: list[str] | None = None,
        session: Session = None,  # type: ignore
    ) -> dict:
        lock_catalog_writer_rom(session, rom_id)
        note = RomNote(
            rom_id=rom_id,
            user_id=user_id,
            title=title,
            content=content,
            is_public=is_public,
            tags=tags or [],
        )
        session.add(note)
        session.flush()  # To get the ID

        # Return dict to avoid detached instance issues
        return {
            "id": note.id,
            "title": note.title,
            "content": note.content,
            "is_public": note.is_public,
            "tags": note.tags,
            "created_at": note.created_at,
            "updated_at": note.updated_at,
            "rom_id": note.rom_id,
            "user_id": note.user_id,
        }

    @begin_session
    def update_rom_note(
        self,
        note_id: int,
        user_id: int,
        rom_id: int,
        session: Session = None,  # type: ignore
        **fields,
    ) -> dict | None:
        if fields.keys() <= {"title", "content", "is_public", "tags"}:
            lock_catalog_writer_rom(session, rom_id)
        note = (
            session.query(RomNote)
            .filter(
                RomNote.id == note_id,
                RomNote.user_id == user_id,
                RomNote.rom_id == rom_id,
            )
            .first()
        )

        if not note:
            return None

        for field, value in fields.items():
            if hasattr(note, field):
                setattr(note, field, value)

        session.flush()  # Ensure changes are committed

        # Return dict to avoid detached instance issues
        return {
            "id": note.id,
            "title": note.title,
            "content": note.content,
            "is_public": note.is_public,
            "tags": note.tags,
            "created_at": note.created_at,
            "updated_at": note.updated_at,
            "rom_id": note.rom_id,
            "user_id": note.user_id,
        }

    @begin_session
    def delete_rom_note(
        self,
        note_id: int,
        user_id: int,
        rom_id: int,
        session: Session = None,  # type: ignore
    ) -> bool:
        if not lock_backup_write(
            session,
            owner_id=rom_id,
            note_id=note_id,
            note_user_id=user_id,
            note_rom_id=rom_id,
        ):
            return False
        result = session.execute(
            delete(RomNote).where(
                and_(
                    RomNote.id == note_id,
                    RomNote.user_id == user_id,
                    RomNote.rom_id == rom_id,
                )
            )
        )
        return result.rowcount > 0

    @begin_session
    @with_details
    def get_rom_by_metadata_id(
        self,
        igdb_id: int | None = None,
        moby_id: int | None = None,
        ss_id: int | None = None,
        ra_id: int | None = None,
        launchbox_id: int | None = None,
        hasheous_id: int | None = None,
        tgdb_id: int | None = None,
        flashpoint_id: str | None = None,
        hltb_id: int | None = None,
        *,
        query: Query = None,  # type: ignore
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """
        Get a ROM by any metadata ID.

        Returns the first ROM that matches any of the provided metadata IDs.
        """
        # Build filters for non-nil IDs
        filters = [
            column == value
            for value, column in [
                (igdb_id, Rom.igdb_id),
                (moby_id, Rom.moby_id),
                (ss_id, Rom.ss_id),
                (ra_id, Rom.ra_id),
                (launchbox_id, Rom.launchbox_id),
                (hasheous_id, Rom.hasheous_id),
                (tgdb_id, Rom.tgdb_id),
                (flashpoint_id, Rom.flashpoint_id),
                (hltb_id, Rom.hltb_id),
            ]
            if value is not None
        ]

        if not filters:
            return None

        # Return the first ROM matching any of the provided metadata IDs
        return session.scalar(query.filter(or_(*filters)).limit(1))
