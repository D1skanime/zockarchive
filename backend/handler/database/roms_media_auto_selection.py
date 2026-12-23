"""Locked lifecycle for automatic owned-media display selection.

The lifecycle distinguishes an editor's durable choice from automatic work that
is still waiting for a published candidate. It never fetches media and only
appends stable gallery choices, so a later catalog publication cannot rotate a
successful selection or restore a deliberate clear.
"""

from sqlalchemy.orm import Session

from handler.database.roms_media_selection_helpers import (
    has_placement,
    selection_role_for_surface,
)
from handler.metadata.owned_media_initialization import select_initial_owned_media
from models.rom import (
    Rom,
    RomOwnedMediaPlacement,
    RomOwnedMediaSelectionOrigin,
    RomOwnedMediaSelectionRole,
    RomOwnedMediaSelectionState,
    RomOwnedMediaSurface,
)

_AUTOMATIC_ORIGINS = frozenset(
    {
        RomOwnedMediaSelectionOrigin.AUTOMATIC,
        RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING,
    }
)
_GALLERY_SURFACES = {
    RomOwnedMediaSelectionRole.SCREENSHOTS: RomOwnedMediaSurface.OVERVIEW,
    RomOwnedMediaSelectionRole.BACKGROUNDS: RomOwnedMediaSurface.BACKGROUND,
}


def selection_state(
    rom: Rom, selection_role: RomOwnedMediaSelectionRole
) -> RomOwnedMediaSelectionState | None:
    """Return one role's durable intent from the locked ROM aggregate."""
    return next(
        (
            state
            for state in rom.owned_media_selection_states
            if state.selection_role is selection_role
        ),
        None,
    )


def record_selection_intent(
    rom: Rom,
    selection_role: RomOwnedMediaSelectionRole,
    origin: RomOwnedMediaSelectionOrigin,
) -> RomOwnedMediaSelectionState:
    """Create intent once, with editor actions taking precedence over policy."""
    state = selection_state(rom, selection_role)
    if state is None:
        state = RomOwnedMediaSelectionState(
            rom_id=rom.id, selection_role=selection_role, origin=origin
        )
        rom.owned_media_selection_states.append(state)
    elif origin is RomOwnedMediaSelectionOrigin.MANUAL:
        state.origin = origin
    return state


def _current_placement_ids(rom: Rom, surface: RomOwnedMediaSurface) -> set[int]:
    return {
        placement.media_id
        for placement in rom.owned_media_placements
        if placement.surface is surface
    }


def _append_gallery_candidates(
    session: Session, rom: Rom, surface: RomOwnedMediaSurface, candidates: list[int]
) -> bool:
    current_ids = _current_placement_ids(rom, surface)
    position = len(current_ids)
    added = False
    for media_id in candidates:
        if position >= 5:
            break
        if media_id in current_ids:
            continue
        rom.owned_media_placements.append(
            RomOwnedMediaPlacement(
                rom_id=rom.id,
                media_id=media_id,
                surface=surface,
                position=position,
            )
        )
        current_ids.add(media_id)
        position += 1
        added = True
    return added


def _apply_automatic_role(
    session: Session, rom: Rom, selection_role: RomOwnedMediaSelectionRole
) -> bool:
    state = selection_state(rom, selection_role)
    if state is None or state.origin not in _AUTOMATIC_ORIGINS:
        return False

    selection = select_initial_owned_media(rom)
    if selection_role is RomOwnedMediaSelectionRole.HERO:
        if (
            state.origin is RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING
            and selection.hero_id is not None
        ):
            rom.active_owned_hero_media_id = selection.hero_id
            state.origin = RomOwnedMediaSelectionOrigin.AUTOMATIC
            return True
        return False
    if selection_role is RomOwnedMediaSelectionRole.LOGO:
        if (
            state.origin is RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING
            and selection.logo_id is not None
        ):
            rom.active_owned_logo_media_id = selection.logo_id
            state.origin = RomOwnedMediaSelectionOrigin.AUTOMATIC
            return True
        return False

    surface = _GALLERY_SURFACES[selection_role]
    candidates = (
        selection.screenshot_ids
        if selection_role is RomOwnedMediaSelectionRole.SCREENSHOTS
        else selection.background_ids
    )
    changed = _append_gallery_candidates(session, rom, surface, candidates)
    if _current_placement_ids(rom, surface):
        state.origin = RomOwnedMediaSelectionOrigin.AUTOMATIC
    return changed


def initialize_automatic_owned_media_selection(session: Session, rom: Rom) -> bool:
    """Start first-identity selection, preserving legacy populated roles as manual."""
    existing = {
        RomOwnedMediaSelectionRole.HERO: rom.active_owned_hero_media_id is not None,
        RomOwnedMediaSelectionRole.LOGO: rom.active_owned_logo_media_id is not None,
        RomOwnedMediaSelectionRole.SCREENSHOTS: has_placement(
            rom, RomOwnedMediaSurface.OVERVIEW
        ),
        RomOwnedMediaSelectionRole.BACKGROUNDS: has_placement(
            rom, RomOwnedMediaSurface.BACKGROUND
        ),
    }
    for selection_role, has_existing_choice in existing.items():
        if selection_state(rom, selection_role) is None:
            record_selection_intent(
                rom,
                selection_role,
                (
                    RomOwnedMediaSelectionOrigin.MANUAL
                    if has_existing_choice
                    else RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING
                ),
            )
    return fill_published_automatic_owned_media_selection(session, rom)


def initialize_steam_automatic_gallery_selection(session: Session, rom: Rom) -> bool:
    """Mark only Steam's own empty-gallery initialization as automatic."""
    for surface in (
        RomOwnedMediaSurface.OVERVIEW,
        RomOwnedMediaSurface.BACKGROUND,
    ):
        selection_role = selection_role_for_surface(surface)
        if selection_role is None or selection_state(rom, selection_role) is not None:
            continue
        record_selection_intent(
            rom,
            selection_role,
            (
                RomOwnedMediaSelectionOrigin.MANUAL
                if has_placement(rom, surface)
                else RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING
            ),
        )
    return fill_published_automatic_owned_media_selection(session, rom)


def fill_published_automatic_owned_media_selection(session: Session, rom: Rom) -> bool:
    """Fill only established automatic roles after a normal catalog publication."""
    changed = False
    for selection_role in RomOwnedMediaSelectionRole:
        changed = _apply_automatic_role(session, rom, selection_role) or changed
    return changed
