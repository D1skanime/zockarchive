# mypy: disable-error-code="name-defined, attr-defined, var-annotated"
# ruff: noqa: F403, F405
from . import catalog_visibility
from .roms_shared import *


class RomMusicFilterMixin:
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
        clauses: list[Any] = [catalog_visibility.public_catalog_predicate()]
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
