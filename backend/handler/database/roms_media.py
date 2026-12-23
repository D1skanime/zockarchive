"""ROM-level owned media uploads/provider reconciliation and background audio.

Covers uploaded/provider-sourced owned media creation (`RomOwnedMedia`) and
the local/owned background-audio selection on a ROM. Gallery-surface
placement and deletion live in `roms_media_placements.py`, the Steam
scan-time inventory reconciliation in `roms_media_steam.py`, and the
cleanup-intent lifecycle plus locked reference reads in
`roms_media_cleanup.py`. PC-component-scoped media lives in
`roms_components.py`; none of these mutate anything but the ROM-level
aggregate.
"""

from datetime import datetime, timezone
from typing import NamedTuple

from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.provider_media_suppression import (
    is_suppressed,
    suppressed_candidates,
)
from handler.database.roms_media_auto_selection import (
    fill_published_automatic_owned_media_selection,
)
from models.rom import (
    Rom,
    RomFileCategory,
    RomLocalBackgroundAudio,
    RomOwnedBackgroundAudio,
    RomOwnedMedia,
    RomOwnedMediaOrigin,
    RomOwnedMediaRole,
    RomOwnedMediaState,
    validate_owned_media_display_label,
)


class AppliedOwnedMedia(NamedTuple):
    rom: Rom
    media: RomOwnedMedia
    owned_paths: list[str]


class RomMediaMutationMixin:
    """Mixed into `DBRomsHandler`, which provides both locking helpers below.

    They stay defined directly on the concrete handler (not here) because a
    method defined on the concrete class always wins the MRO lookup over any
    mixin, which is what lets `ParentCoverMutationMixin` depend on
    `_get_locked_owned_media_rom` through the same kind of stub without the
    two mixins' declarations racing each other for priority.
    """

    def _get_locked_owned_media_rom(
        self,
        session: Session,
        rom_id: int,
        expected_updated_at: datetime | None = None,
    ) -> Rom | None:
        raise NotImplementedError

    def _get_locked_local_background_audio_rom(
        self, session: Session, rom_id: int, expected_updated_at: datetime
    ) -> Rom | None:
        raise NotImplementedError

    @begin_session
    def replace_local_background_audio(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        file_ids: list[int],
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        if len(file_ids) != len(set(file_ids)):
            return None
        rom = self._get_locked_local_background_audio_rom(
            session, rom_id, expected_updated_at
        )
        if rom is None:
            return None
        valid_file_ids = {
            file.id for file in rom.files if file.category == RomFileCategory.SOUNDTRACK
        }
        if not set(file_ids).issubset(valid_file_ids):
            return None
        for selection in rom.local_background_audio:
            session.delete(selection)
        session.flush()
        session.add_all(
            RomLocalBackgroundAudio(rom=rom, rom_file_id=file_id)
            for file_id in file_ids
        )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

    @begin_session
    def replace_owned_background_audio(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        media_ids: list[int],
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        if len(media_ids) != len(set(media_ids)):
            return None
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None:
            return None
        valid_media_ids = {
            media.id
            for media in rom.owned_media
            if media.state == RomOwnedMediaState.ACTIVE
            and media.role == RomOwnedMediaRole.SOUNDTRACK
        }
        if not set(media_ids).issubset(valid_media_ids):
            return None
        for selection in rom.owned_background_audio:
            session.delete(selection)
        session.flush()
        session.add_all(
            RomOwnedBackgroundAudio(rom=rom, media_id=media_id)
            for media_id in media_ids
        )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

    @begin_session
    def get_owned_media_catalog(
        self, rom_id: int, session: Session = None  # type: ignore
    ) -> list[RomOwnedMedia]:
        rom = self._get_locked_owned_media_rom(session, rom_id)
        if rom is None:
            return []
        return [
            media
            for media in rom.owned_media
            if media.state == RomOwnedMediaState.ACTIVE
        ]

    @begin_session
    def create_owned_upload_media(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        role: RomOwnedMediaRole,
        display_label: str,
        mime_type: str,
        owned_path: str,
        session: Session = None,  # type: ignore
    ) -> AppliedOwnedMedia | None:
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if (
            rom is None
            or role
            not in {
                RomOwnedMediaRole.COVER,
                RomOwnedMediaRole.ARTWORK,
                RomOwnedMediaRole.LOGO,
                RomOwnedMediaRole.HERO,
                RomOwnedMediaRole.SOUNDTRACK,
            }
            or not owned_path
            or owned_path.startswith("/")
            or ".." in owned_path
        ):
            return None
        try:
            validate_owned_media_display_label(display_label)
        except ValueError:
            return None
        media = RomOwnedMedia(
            rom_id=rom.id,
            origin=RomOwnedMediaOrigin.UPLOAD,
            role=role,
            display_label=display_label,
            mime_type=mime_type,
            owned_path=owned_path,
        )
        rom.owned_media.append(media)
        session.flush()
        fill_published_automatic_owned_media_selection(session, rom)
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedOwnedMedia(rom, media, [])

    @begin_session
    def reconcile_provider_owned_media(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        provider: str,
        provider_media_id: str,
        role: RomOwnedMediaRole,
        display_label: str,
        mime_type: str,
        owned_path: str,
        session: Session = None,  # type: ignore
    ) -> AppliedOwnedMedia | None:
        """Reconcile provider output without overriding durable operator deletion."""
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if (
            rom is None
            or not provider
            or not provider_media_id
            or role
            not in {
                RomOwnedMediaRole.COVER,
                RomOwnedMediaRole.SCREENSHOT,
                RomOwnedMediaRole.ARTWORK,
                RomOwnedMediaRole.LOGO,
                RomOwnedMediaRole.HERO,
            }
            or not owned_path
            or owned_path.startswith("/")
            or ".." in owned_path
        ):
            return None
        try:
            validate_owned_media_display_label(display_label)
        except ValueError:
            return None
        media = next(
            (
                item
                for item in rom.owned_media
                if item.provider == provider
                and item.provider_media_id == provider_media_id
            ),
            None,
        )
        if is_suppressed(rom.owned_media, provider, provider_media_id, role):
            return None
        if media is None:
            media = RomOwnedMedia(
                rom_id=rom.id,
                origin=RomOwnedMediaOrigin.PROVIDER,
                role=role,
                display_label=display_label,
                mime_type=mime_type,
                owned_path=owned_path,
                provider=provider,
                provider_media_id=provider_media_id,
            )
            rom.owned_media.append(media)
            session.flush()
        else:
            if media.role != role:
                return None
            media.state = RomOwnedMediaState.ACTIVE
            media.operator_suppressed = False
            media.mime_type = mime_type
            media.owned_path = owned_path
        fill_published_automatic_owned_media_selection(session, rom)
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedOwnedMedia(rom, media, [])

    @begin_session
    def get_provider_media_suppressions(self, rom_id, candidates, *, session=None):
        """Read persisted suppression without granting mutation authority."""
        return suppressed_candidates(session, rom_id, candidates)
