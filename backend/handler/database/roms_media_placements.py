"""Gallery-surface placement and deletion of ROM-level owned media.

Placement selects which active owned-media rows appear on a given gallery
surface (overview, background, soundtrack). The same locked catalog mutation
owns the optional active-logo pointer, which accepts only an active logo from
the same ROM and is cleared before a selected candidate is deleted. Deletion
tombstones provider-sourced media (so a later scan can resurrect or
re-suppress it) but hard-deletes uploads.
"""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.roms_media import AppliedOwnedMedia
from models.rom import (
    Rom,
    RomOwnedMediaOrigin,
    RomOwnedMediaPlacement,
    RomOwnedMediaRole,
    RomOwnedMediaSelectionOrigin,
    RomOwnedMediaSelectionRole,
    RomOwnedMediaSelectionState,
    RomOwnedMediaState,
    RomOwnedMediaSurface,
)


class RomMediaPlacementMixin:
    """Own locked display placement and first-selection intent mutations."""

    def _get_locked_owned_media_rom(
        self,
        session: Session,
        rom_id: int,
        expected_updated_at: datetime | None = None,
    ) -> Rom | None:
        raise NotImplementedError

    @staticmethod
    def _is_owned_media_surface_compatible(
        role: RomOwnedMediaRole, surface: RomOwnedMediaSurface
    ) -> bool:
        if surface == RomOwnedMediaSurface.SOUNDTRACK:
            return role == RomOwnedMediaRole.SOUNDTRACK
        return role in {RomOwnedMediaRole.SCREENSHOT, RomOwnedMediaRole.ARTWORK}

    @staticmethod
    def _selection_state(
        rom: Rom, selection_role: RomOwnedMediaSelectionRole
    ) -> RomOwnedMediaSelectionState | None:
        return next(
            (
                state
                for state in rom.owned_media_selection_states
                if state.selection_role is selection_role
            ),
            None,
        )

    @classmethod
    def _record_selection_intent(
        cls,
        session: Session,
        rom: Rom,
        selection_role: RomOwnedMediaSelectionRole,
        origin: RomOwnedMediaSelectionOrigin,
    ) -> None:
        state = cls._selection_state(rom, selection_role)
        if state is None:
            state = RomOwnedMediaSelectionState(
                rom_id=rom.id, selection_role=selection_role, origin=origin
            )
            rom.owned_media_selection_states.append(state)
        elif origin is RomOwnedMediaSelectionOrigin.MANUAL:
            state.origin = origin

    @staticmethod
    def _has_placement(rom: Rom, surface: RomOwnedMediaSurface) -> bool:
        return any(item.surface is surface for item in rom.owned_media_placements)

    @staticmethod
    def _selection_role_for_surface(
        surface: RomOwnedMediaSurface,
    ) -> RomOwnedMediaSelectionRole | None:
        if surface is RomOwnedMediaSurface.OVERVIEW:
            return RomOwnedMediaSelectionRole.SCREENSHOTS
        if surface is RomOwnedMediaSurface.BACKGROUND:
            return RomOwnedMediaSelectionRole.BACKGROUNDS
        return None

    @staticmethod
    def _eligible_media(rom: Rom, roles: set[RomOwnedMediaRole]) -> list:
        return sorted(
            (
                media
                for media in rom.owned_media
                if media.role in roles
                and media.state is RomOwnedMediaState.ACTIVE
                and not media.operator_suppressed
                and media.owned_path
            ),
            key=lambda media: media.id,
        )

    @staticmethod
    def _interleave_backgrounds(artwork: list, screenshots: list) -> list:
        """Mix both eligible categories deterministically, bounded by callers."""
        mixed = []
        groups = (artwork, screenshots)
        first, second = groups if artwork[0].id <= screenshots[0].id else groups[::-1]
        for index in range(max(len(first), len(second))):
            if index < len(first):
                mixed.append(first[index])
            if index < len(second):
                mixed.append(second[index])
        return mixed

    @begin_session
    def initialize_owned_media_selection(
        self, rom_id: int, session: Session = None  # type: ignore
    ) -> Rom | None:
        """Apply one first-identity selection from the persisted owned catalog.

        A state row is written even when a role has no candidate. This preserves
        scarcity and intentional empty results, so refreshes cannot retry or
        replace a later manual clear.
        """
        rom = self._get_locked_owned_media_rom(session, rom_id)
        if rom is None:
            return None

        existing = {
            RomOwnedMediaSelectionRole.HERO: rom.active_owned_hero_media_id is not None,
            RomOwnedMediaSelectionRole.LOGO: rom.active_owned_logo_media_id is not None,
            RomOwnedMediaSelectionRole.SCREENSHOTS: self._has_placement(
                rom, RomOwnedMediaSurface.OVERVIEW
            ),
            RomOwnedMediaSelectionRole.BACKGROUNDS: self._has_placement(
                rom, RomOwnedMediaSurface.BACKGROUND
            ),
        }
        for selection_role, has_existing_choice in existing.items():
            if (
                has_existing_choice
                and self._selection_state(rom, selection_role) is None
            ):
                self._record_selection_intent(
                    session,
                    rom,
                    selection_role,
                    RomOwnedMediaSelectionOrigin.MANUAL,
                )

        if self._selection_state(rom, RomOwnedMediaSelectionRole.HERO) is None:
            candidates = self._eligible_media(rom, {RomOwnedMediaRole.HERO})
            rom.active_owned_hero_media_id = candidates[0].id if candidates else None
            self._record_selection_intent(
                session,
                rom,
                RomOwnedMediaSelectionRole.HERO,
                RomOwnedMediaSelectionOrigin.AUTOMATIC,
            )
        if self._selection_state(rom, RomOwnedMediaSelectionRole.LOGO) is None:
            candidates = self._eligible_media(rom, {RomOwnedMediaRole.LOGO})
            rom.active_owned_logo_media_id = candidates[0].id if candidates else None
            self._record_selection_intent(
                session,
                rom,
                RomOwnedMediaSelectionRole.LOGO,
                RomOwnedMediaSelectionOrigin.AUTOMATIC,
            )
        if self._selection_state(rom, RomOwnedMediaSelectionRole.SCREENSHOTS) is None:
            candidates = self._eligible_media(rom, {RomOwnedMediaRole.SCREENSHOT})[:5]
            session.add_all(
                RomOwnedMediaPlacement(
                    rom_id=rom.id,
                    media_id=media.id,
                    surface=RomOwnedMediaSurface.OVERVIEW,
                    position=position,
                )
                for position, media in enumerate(candidates)
            )
            self._record_selection_intent(
                session,
                rom,
                RomOwnedMediaSelectionRole.SCREENSHOTS,
                RomOwnedMediaSelectionOrigin.AUTOMATIC,
            )
        if self._selection_state(rom, RomOwnedMediaSelectionRole.BACKGROUNDS) is None:
            artwork = self._eligible_media(rom, {RomOwnedMediaRole.ARTWORK})
            screenshots = self._eligible_media(rom, {RomOwnedMediaRole.SCREENSHOT})
            candidates = (
                self._interleave_backgrounds(artwork, screenshots)
                if artwork and screenshots
                else artwork or screenshots
            )[:5]
            session.add_all(
                RomOwnedMediaPlacement(
                    rom_id=rom.id,
                    media_id=media.id,
                    surface=RomOwnedMediaSurface.BACKGROUND,
                    position=position,
                )
                for position, media in enumerate(candidates)
            )
            self._record_selection_intent(
                session,
                rom,
                RomOwnedMediaSelectionRole.BACKGROUNDS,
                RomOwnedMediaSelectionOrigin.AUTOMATIC,
            )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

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
            selection_role = self._selection_role_for_surface(surface)
            if selection_role is not None:
                self._record_selection_intent(
                    session, rom, selection_role, RomOwnedMediaSelectionOrigin.MANUAL
                )
            return rom
        selection_role = self._selection_role_for_surface(surface)
        if selection_role is not None:
            self._record_selection_intent(
                session, rom, selection_role, RomOwnedMediaSelectionOrigin.MANUAL
            )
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
        selection_role = self._selection_role_for_surface(surface)
        if selection_role is not None:
            self._record_selection_intent(
                session, rom, selection_role, RomOwnedMediaSelectionOrigin.MANUAL
            )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

    @begin_session
    def set_active_owned_logo_media(
        self,
        rom_id: int,
        media_id: int | None,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Select one active logo candidate, or clear the optional reference."""
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None:
            return None
        if media_id is not None:
            media = next(
                (
                    item
                    for item in rom.owned_media
                    if item.id == media_id
                    and item.role is RomOwnedMediaRole.LOGO
                    and item.state is RomOwnedMediaState.ACTIVE
                    and item.owned_path
                ),
                None,
            )
            if media is None:
                return None
            rom.active_owned_logo_media_id = media.id
        else:
            rom.active_owned_logo_media_id = None
        self._record_selection_intent(
            session,
            rom,
            RomOwnedMediaSelectionRole.LOGO,
            RomOwnedMediaSelectionOrigin.MANUAL,
        )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

    @begin_session
    def set_active_owned_hero_media(
        self,
        rom_id: int,
        media_id: int | None,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Select one active Hero without changing background placements."""
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None:
            return None
        if media_id is not None:
            media = next(
                (
                    item
                    for item in rom.owned_media
                    if item.id == media_id
                    and item.role is RomOwnedMediaRole.HERO
                    and item.state is RomOwnedMediaState.ACTIVE
                    and item.owned_path
                ),
                None,
            )
            if media is None:
                return None
            rom.active_owned_hero_media_id = media.id
        else:
            rom.active_owned_hero_media_id = None
        self._record_selection_intent(
            session,
            rom,
            RomOwnedMediaSelectionRole.HERO,
            RomOwnedMediaSelectionOrigin.MANUAL,
        )
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return rom

    @begin_session
    def set_owned_hero_focus(
        self,
        rom_id: int,
        media_id: int,
        focus_x: float | None,
        focus_y: float | None,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> Rom | None:
        """Persist one complete Hero focus point through the locked media boundary."""
        if (focus_x is None) != (focus_y is None):
            return None
        rom = self._get_locked_owned_media_rom(session, rom_id, expected_updated_at)
        if rom is None:
            return None
        media = next(
            (
                item
                for item in rom.owned_media
                if item.id == media_id
                and item.role is RomOwnedMediaRole.HERO
                and item.state is RomOwnedMediaState.ACTIVE
            ),
            None,
        )
        if media is None:
            return None
        # Keep automatic detector output and editor updates on one complete pair.
        media.focus_x = Decimal(str(focus_x)) if focus_x is not None else None
        media.focus_y = Decimal(str(focus_y)) if focus_y is not None else None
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
        if rom.active_owned_logo_media_id == media_id:
            rom.active_owned_logo_media_id = None
        if rom.active_owned_hero_media_id == media_id:
            rom.active_owned_hero_media_id = None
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
