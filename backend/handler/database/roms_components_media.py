"""PC component owned-media CRUD (uploads and direct mutation/deletion).

Provider-sourced import and the scan-time dedup reconciliation live in
`roms_components_provider_media.py`, which depends on
`AppliedPcComponentOwnedMedia` from here.
"""

from datetime import datetime, timezone
from typing import NamedTuple

from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.catalog_rom_fence import lock_catalog_writer_rom
from models.rom import (
    RomComponent,
    RomComponentOwnedMedia,
    RomComponentOwnedMediaOrigin,
    RomComponentOwnedMediaRole,
)
from models.user import User


class AppliedPcComponentOwnedMedia(NamedTuple):
    media: RomComponentOwnedMedia
    replaced_owned_paths: list[str]


class RomComponentMediaMutationMixin:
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
        raise NotImplementedError

    @begin_session
    def get_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> list[RomComponentOwnedMedia]:
        if session.get(User, user_id) is None:
            return []
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, with_owned_media=True
        )
        return list(component.owned_media) if component is not None else []

    @begin_session
    def create_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        expected_updated_at: datetime,
        role: RomComponentOwnedMediaRole,
        mime_type: str,
        owned_path: str,
        origin: RomComponentOwnedMediaOrigin,
        provider: str | None = None,
        provider_media_id: str | None = None,
        content_sha256: str | None = None,
        session: Session = None,  # type: ignore
    ) -> AppliedPcComponentOwnedMedia | None:
        lock_catalog_writer_rom(session, rom_id)
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None

        if origin == RomComponentOwnedMediaOrigin.PROVIDER and provider:
            existing = next(
                (
                    item
                    for item in component.owned_media
                    if item.origin == origin
                    and item.provider == provider
                    and item.role == role
                    and (
                        (
                            provider_media_id is not None
                            and item.provider_media_id == provider_media_id
                        )
                        or (
                            content_sha256 is not None
                            and item.content_sha256 == content_sha256
                        )
                    )
                ),
                None,
            )
            if existing is not None:
                replaced_owned_paths = (
                    [existing.owned_path] if existing.owned_path != owned_path else []
                )
                existing.mime_type = mime_type
                existing.owned_path = owned_path
                existing.provider_media_id = provider_media_id
                existing.content_sha256 = content_sha256
                component.updated_at = datetime.now(timezone.utc)
                session.flush()
                return AppliedPcComponentOwnedMedia(existing, replaced_owned_paths)

        replaced_owned_paths = []
        if role not in {
            RomComponentOwnedMediaRole.GALLERY,
            RomComponentOwnedMediaRole.SCREENSHOT,
            RomComponentOwnedMediaRole.SOUNDTRACK,
            RomComponentOwnedMediaRole.COVER,
        }:
            for existing in component.owned_media:
                if existing.role != role:
                    continue
                if existing.owned_path != owned_path:
                    replaced_owned_paths.append(existing.owned_path)
                session.delete(existing)
            session.flush()

        media = RomComponentOwnedMedia(
            component_id=component.id,
            role=role,
            mime_type=mime_type,
            owned_path=owned_path,
            origin=origin,
            provider=provider,
            provider_media_id=provider_media_id,
            content_sha256=content_sha256,
        )
        session.add(media)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedPcComponentOwnedMedia(media, replaced_owned_paths)

    @begin_session
    def update_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        media_id: int,
        expected_updated_at: datetime,
        role: RomComponentOwnedMediaRole,
        mime_type: str,
        owned_path: str,
        origin: RomComponentOwnedMediaOrigin,
        provider: str | None = None,
        provider_media_id: str | None = None,
        session: Session = None,  # type: ignore
    ) -> AppliedPcComponentOwnedMedia | None:
        lock_catalog_writer_rom(session, rom_id)
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None
        media = next(
            (item for item in component.owned_media if item.id == media_id), None
        )
        if media is None:
            return None

        replaced_owned_paths = (
            [media.owned_path] if media.owned_path != owned_path else []
        )
        media.role = role
        media.mime_type = mime_type
        media.owned_path = owned_path
        media.origin = origin
        media.provider = provider
        media.provider_media_id = provider_media_id
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedPcComponentOwnedMedia(media, replaced_owned_paths)

    @begin_session
    def delete_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        media_id: int,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> str | None:
        lock_catalog_writer_rom(session, rom_id)
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None
        media = next(
            (item for item in component.owned_media if item.id == media_id), None
        )
        if media is None:
            return None
        if component.active_owned_cover_media_id == media_id:
            component.active_owned_cover_media_id = None
        owned_path = media.owned_path
        session.delete(media)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return owned_path
