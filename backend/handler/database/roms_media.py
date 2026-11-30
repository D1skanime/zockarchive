"""ROM-level owned media and background-audio selection mutations.

Covers uploaded/provider-sourced owned media (`RomOwnedMedia`), its placement
on gallery surfaces, the owned-media cleanup intent lifecycle, and the
local/owned background-audio selection on a ROM. PC-component-scoped media
lives in `roms_components.py` instead; this module only mutates the
ROM-level aggregate.
"""

from collections.abc import Sequence
from datetime import datetime, timezone
from typing import NamedTuple

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.provider_media_suppression import (
    is_suppressed,
    suppressed_candidates,
)
from models.owned_media_cleanup import OwnedMediaCleanupIntent, OwnedMediaCleanupState
from models.rom import (
    METADATA_SOURCE_COLUMNS,
    Rom,
    RomComponent,
    RomComponentLocalMedia,
    RomComponentMetadata,
    RomComponentOwnedMedia,
    RomFileCategory,
    RomLocalBackgroundAudio,
    RomOwnedBackgroundAudio,
    RomOwnedMedia,
    RomOwnedMediaOrigin,
    RomOwnedMediaPlacement,
    RomOwnedMediaRole,
    RomOwnedMediaState,
    RomOwnedMediaSurface,
    TrackMeta,
    validate_owned_media_display_label,
)


class AppliedOwnedMedia(NamedTuple):
    rom: Rom
    media: RomOwnedMedia
    owned_paths: list[str]


class SteamOwnedMediaInventoryItem(NamedTuple):
    provider_media_id: str
    role: RomOwnedMediaRole
    display_label: str
    mime_type: str
    owned_path: str


class ReconciledSteamOwnedMediaInventory(NamedTuple):
    rom: Rom
    unreferenced_owned_paths: list[str]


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
        session.add(media)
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
            session.add(media)
        else:
            if media.role != role:
                return None
            media.state = RomOwnedMediaState.ACTIVE
            media.operator_suppressed = False
            media.mime_type = mime_type
            media.owned_path = owned_path
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedOwnedMedia(rom, media, [])

    @begin_session
    def get_provider_media_suppressions(self, rom_id, candidates, *, session=None):
        """Read persisted suppression without granting mutation authority."""
        return suppressed_candidates(session, rom_id, candidates)

    @begin_session
    def get_steam_owned_media_inventory(
        self,
        rom_id: int,
        provider_media_ids: Sequence[str],
        session: Session = None,  # type: ignore
    ) -> dict[str, RomOwnedMedia]:
        """Return known Steam candidates so scans can reuse or skip their paths."""
        identities = {identity for identity in provider_media_ids if identity}
        if not identities:
            return {}
        return {
            media.provider_media_id: media
            for media in session.scalars(
                select(RomOwnedMedia).where(
                    RomOwnedMedia.rom_id == rom_id,
                    RomOwnedMedia.origin == RomOwnedMediaOrigin.PROVIDER,
                    RomOwnedMedia.provider == "steam",
                    RomOwnedMedia.provider_media_id.in_(identities),
                )
            )
            if media.provider_media_id is not None
        }

    @begin_session
    def reconcile_steam_owned_media_inventory(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        inventory: Sequence[SteamOwnedMediaInventoryItem],
        session: Session = None,  # type: ignore
    ) -> ReconciledSteamOwnedMediaInventory | None:
        """Atomically reconcile a complete, already-stored Steam inventory for a scan."""
        identities = [item.provider_media_id for item in inventory]
        if len(identities) != len(set(identities)):
            return None
        for item in inventory:
            if (
                not item.provider_media_id
                or item.role
                not in {
                    RomOwnedMediaRole.COVER,
                    RomOwnedMediaRole.SCREENSHOT,
                    RomOwnedMediaRole.ARTWORK,
                }
                or not item.owned_path
                or item.owned_path.startswith("/")
                or ".." in item.owned_path
            ):
                return None
            try:
                validate_owned_media_display_label(item.display_label)
            except ValueError:
                return None

        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None:
            return None
        steam_media = {
            media.provider_media_id: media
            for media in rom.owned_media
            if media.origin == RomOwnedMediaOrigin.PROVIDER
            and media.provider == "steam"
            and media.provider_media_id is not None
        }
        inventory_by_id = {item.provider_media_id: item for item in inventory}
        changed = False
        retired: list[tuple[int, str]] = []
        active_inventory: list[RomOwnedMedia] = []
        for item in inventory:
            media = steam_media.get(item.provider_media_id)
            if is_suppressed(
                rom.owned_media, "steam", item.provider_media_id, item.role
            ):
                continue
            if media is None:
                media = RomOwnedMedia(
                    rom_id=rom.id,
                    origin=RomOwnedMediaOrigin.PROVIDER,
                    provider="steam",
                    provider_media_id=item.provider_media_id,
                    role=item.role,
                    display_label=item.display_label,
                    mime_type=item.mime_type,
                    owned_path=item.owned_path,
                )
                session.add(media)
                changed = True
            else:
                if media.role != item.role:
                    return None
                if media.owned_path != item.owned_path and media.owned_path:
                    retired.append((media.id, media.owned_path))
                if (
                    media.state != RomOwnedMediaState.ACTIVE
                    or media.owned_path != item.owned_path
                    or media.mime_type != item.mime_type
                    or media.display_label != item.display_label
                ):
                    media.state = RomOwnedMediaState.ACTIVE
                    media.operator_suppressed = False
                    media.owned_path = item.owned_path
                    media.mime_type = item.mime_type
                    media.display_label = item.display_label
                    changed = True
            active_inventory.append(media)

        for identity, media in steam_media.items():
            if identity in inventory_by_id or media.state != RomOwnedMediaState.ACTIVE:
                continue
            if media.owned_path:
                retired.append((media.id, media.owned_path))
            for placement in list(media.placements):
                session.delete(placement)
            media.owned_path = None
            media.state = RomOwnedMediaState.TOMBSTONED
            media.operator_suppressed = False
            changed = True

        if not any(
            item.surface == RomOwnedMediaSurface.OVERVIEW
            for item in rom.owned_media_placements
        ):
            overview_media = [
                *(
                    item
                    for item in active_inventory
                    if item.role == RomOwnedMediaRole.ARTWORK
                ),
                *(
                    item
                    for item in active_inventory
                    if item.role == RomOwnedMediaRole.SCREENSHOT
                ),
            ]
            for position, media in enumerate(overview_media):
                session.add(
                    RomOwnedMediaPlacement(
                        rom=rom,
                        media=media,
                        surface=RomOwnedMediaSurface.OVERVIEW,
                        position=position,
                    )
                )
            changed = changed or bool(overview_media)

        if not any(
            item.surface == RomOwnedMediaSurface.BACKGROUND
            for item in rom.owned_media_placements
        ):
            media = next(
                (
                    item
                    for item in active_inventory
                    if item.role == RomOwnedMediaRole.SCREENSHOT
                ),
                None,
            )
            if media is not None:
                session.add(
                    RomOwnedMediaPlacement(
                        rom=rom,
                        media=media,
                        surface=RomOwnedMediaSurface.BACKGROUND,
                        position=0,
                    )
                )
                changed = True

        if not changed:
            return ReconciledSteamOwnedMediaInventory(rom, [])
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        retired_paths: list[str] = []
        for media_id, path in retired:
            still_referenced = session.scalar(
                select(RomOwnedMedia.id).where(
                    RomOwnedMedia.id != media_id,
                    RomOwnedMedia.owned_path == path,
                )
            )
            if still_referenced is None and path not in retired_paths:
                retired_paths.append(path)
        return ReconciledSteamOwnedMediaInventory(rom, retired_paths)

    @staticmethod
    def _is_owned_media_surface_compatible(
        role: RomOwnedMediaRole, surface: RomOwnedMediaSurface
    ) -> bool:
        if surface == RomOwnedMediaSurface.SOUNDTRACK:
            return role == RomOwnedMediaRole.SOUNDTRACK
        return role in {RomOwnedMediaRole.SCREENSHOT, RomOwnedMediaRole.ARTWORK}

    @begin_session
    def set_owned_media_placement(
        self,
        rom_id: int,
        media_id: int,
        expected_updated_at: datetime,
        surface: RomOwnedMediaSurface,
        selected: bool,
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None:
            return None
        media = next(
            (
                item
                for item in rom.owned_media
                if item.id == media_id and item.state == RomOwnedMediaState.ACTIVE
            ),
            None,
        )
        if media is None:
            return None
        if not self._is_owned_media_surface_compatible(media.role, surface):
            return None
        current = [
            item for item in rom.owned_media_placements if item.surface == surface
        ]
        placement = next((item for item in current if item.media_id == media_id), None)
        if selected and placement is None:
            session.add(
                RomOwnedMediaPlacement(
                    rom_id=rom.id,
                    media_id=media.id,
                    surface=surface,
                    position=len(current),
                )
            )
        elif not selected and placement is not None:
            session.delete(placement)
            session.flush()
            for position, item in enumerate(
                sorted(
                    (item for item in current if item.id != placement.id),
                    key=lambda item: item.position,
                )
            ):
                item.position = position
        else:
            return rom
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

    @begin_session
    def replace_owned_media_placements(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        surface: RomOwnedMediaSurface,
        media_ids: list[int],
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None or len(media_ids) != len(set(media_ids)):
            return None
        current = [
            item for item in rom.owned_media_placements if item.surface == surface
        ]
        current_ids = {item.media_id for item in current}
        requested_ids = set(media_ids)
        if current_ids != requested_ids:
            return None
        valid_ids = {
            item.id
            for item in rom.owned_media
            if item.state == RomOwnedMediaState.ACTIVE
        }
        if not requested_ids.issubset(valid_ids):
            return None
        roles_by_id = {item.id: item.role for item in rom.owned_media}
        if not all(
            self._is_owned_media_surface_compatible(roles_by_id[media_id], surface)
            for media_id in media_ids
        ):
            return None
        for item in current:
            session.delete(item)
        session.flush()
        session.add_all(
            RomOwnedMediaPlacement(
                rom_id=rom.id, media_id=media_id, surface=surface, position=position
            )
            for position, media_id in enumerate(media_ids)
        )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

    @begin_session
    def delete_owned_media(
        self,
        rom_id: int,
        media_id: int,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> AppliedOwnedMedia | None:
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None:
            return None
        media = next(
            (
                item
                for item in rom.owned_media
                if item.id == media_id and item.state == RomOwnedMediaState.ACTIVE
            ),
            None,
        )
        if media is None:
            return None
        if rom.active_owned_cover_media_id == media_id:
            rom.active_owned_cover_media_id = None
            rom.path_cover_l = rom.original_cover_path_l
            rom.path_cover_s = rom.original_cover_path_s
            rom.url_cover = rom.original_cover_url
        owned_paths = [media.owned_path] if media.owned_path else []
        if media.origin == RomOwnedMediaOrigin.PROVIDER:
            for placement in list(media.placements):
                session.delete(placement)
            media.placements.clear()
            media.owned_path = None
            media.state = RomOwnedMediaState.TOMBSTONED
            media.operator_suppressed = True
        else:
            session.delete(media)
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedOwnedMedia(rom, media, owned_paths)

    @begin_session
    def locked_scan_media_references(self, rom_id, *, snapshot=False, session=None):
        """Read reference surfaces while holding the catalog parent's write lock."""
        if rom_id is None:
            from handler.database.catalog_media_references import (
                locked_catalog_media_references,
            )

            return locked_catalog_media_references(session)
        rom = (
            session.execute(
                select(Rom.__table__).where(Rom.id == rom_id).with_for_update()
            )
            .mappings()
            .first()
        )
        if rom is None:
            return None if snapshot else []
        if snapshot:
            return dict(rom)
        values = [
            rom["path_cover_s"],
            rom["path_cover_l"],
            rom["path_manual"],
            rom["path_screenshots"],
            *(rom.get(key + "_metadata") for key in METADATA_SOURCE_COLUMNS),
        ]
        components = list(
            session.scalars(
                select(RomComponent.id)
                .where(RomComponent.rom_id == rom_id)
                .with_for_update()
            )
        )
        for model, predicate, field in (
            (RomOwnedMedia, RomOwnedMedia.rom_id == rom_id, "owned_path"),
            (
                RomComponentOwnedMedia,
                RomComponentOwnedMedia.component_id.in_(components),
                "owned_path",
            ),
            (
                RomComponentLocalMedia,
                RomComponentLocalMedia.component_id.in_(components),
                "owned_path",
            ),
            (TrackMeta, TrackMeta.rom_id == rom_id, "cover_path"),
        ):
            values.extend(
                session.scalars(
                    select(getattr(model, field)).where(predicate).with_for_update()
                )
            )
        values.extend(
            dict(row._mapping)
            for row in session.execute(
                select(RomComponentMetadata.__table__)
                .where(RomComponentMetadata.component_id.in_(components))
                .with_for_update()
            )
        )
        return values

    @begin_session
    def create_owned_media_cleanup_intent(
        self,
        rom_id: int,
        media_id: int,
        owned_path: str,
        session: Session = None,  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        if not owned_path or owned_path.startswith("/") or ".." in owned_path:
            return None
        existing = session.scalar(
            select(OwnedMediaCleanupIntent).where(
                OwnedMediaCleanupIntent.owned_path == owned_path
            )
        )
        if existing is not None:
            return existing
        intent = OwnedMediaCleanupIntent(
            rom_id=rom_id, media_id=media_id, owned_path=owned_path
        )
        session.add(intent)
        session.flush()
        return intent

    @begin_session
    def mark_owned_media_cleanup_failed(
        self,
        intent_id: int,
        error_code: str,
        next_attempt_at: datetime | None,
        session: Session = None,  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        intent = session.get(OwnedMediaCleanupIntent, intent_id)
        if intent is None or intent.state in {
            OwnedMediaCleanupState.COMPLETED,
            OwnedMediaCleanupState.FAILED,
        }:
            return None
        intent.attempt_count = min(intent.attempt_count + 1, 8)
        intent.error_code = error_code[:100]
        intent.next_attempt_at = next_attempt_at
        intent.state = (
            OwnedMediaCleanupState.FAILED
            if intent.attempt_count >= 8
            else OwnedMediaCleanupState.PENDING
        )
        session.flush()
        return intent

    @begin_session
    def claim_owned_media_cleanup_intent(
        self, intent_id: int, session: Session = None  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        intent = session.scalar(
            select(OwnedMediaCleanupIntent)
            .where(
                and_(
                    OwnedMediaCleanupIntent.id == intent_id,
                    OwnedMediaCleanupIntent.state == OwnedMediaCleanupState.PENDING,
                )
            )
            .with_for_update()
        )
        if intent is None:
            return None
        intent.state = OwnedMediaCleanupState.PROCESSING
        session.flush()
        return intent

    @begin_session
    def get_due_owned_media_cleanup_intent_ids(
        self, now: datetime, session: Session = None  # type: ignore
    ) -> list[int]:
        return list(
            session.scalars(
                select(OwnedMediaCleanupIntent.id)
                .where(
                    and_(
                        OwnedMediaCleanupIntent.state.in_(
                            [
                                OwnedMediaCleanupState.PENDING,
                                OwnedMediaCleanupState.PROCESSING,
                            ]
                        ),
                        or_(
                            OwnedMediaCleanupIntent.next_attempt_at.is_(None),
                            OwnedMediaCleanupIntent.next_attempt_at <= now,
                        ),
                    )
                )
                .limit(100)
            )
        )

    @begin_session
    def complete_owned_media_cleanup_intent(
        self, intent_id: int, session: Session = None  # type: ignore
    ) -> OwnedMediaCleanupIntent | None:
        intent = session.get(OwnedMediaCleanupIntent, intent_id)
        if intent is None or intent.state != OwnedMediaCleanupState.PROCESSING:
            return None
        intent.state = OwnedMediaCleanupState.COMPLETED
        intent.next_attempt_at = None
        intent.error_code = None
        session.flush()
        return intent
