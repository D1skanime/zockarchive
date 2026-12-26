"""Direct contracts for durable automatic owned-media selection."""

from types import SimpleNamespace
from typing import cast

from handler.database.roms_media_auto_selection import (
    fill_published_automatic_owned_media_selection,
    initialize_automatic_owned_media_selection,
)
from models.rom import (
    Rom,
    RomOwnedMediaRole,
    RomOwnedMediaSelectionOrigin,
    RomOwnedMediaSelectionRole,
    RomOwnedMediaState,
    RomOwnedMediaSurface,
)


def _media(media_id: int, role: RomOwnedMediaRole) -> SimpleNamespace:
    return SimpleNamespace(
        id=media_id,
        role=role,
        state=RomOwnedMediaState.ACTIVE,
        operator_suppressed=False,
        owned_path=f"roms/42/media/{media_id}.webp",
        mime_type="image/webp",
    )


def _rom(*media: SimpleNamespace) -> SimpleNamespace:
    return SimpleNamespace(
        id=42,
        active_owned_hero_media_id=None,
        active_owned_logo_media_id=None,
        owned_media=list(media),
        owned_media_placements=[],
        owned_media_selection_states=[],
    )


def _state_origin(rom: SimpleNamespace, role: RomOwnedMediaSelectionRole):
    return next(
        state.origin
        for state in rom.owned_media_selection_states
        if state.selection_role is role
    )


def _placement_ids(rom: SimpleNamespace, surface: RomOwnedMediaSurface) -> list[int]:
    return [
        placement.media_id
        for placement in rom.owned_media_placements
        if placement.surface is surface
    ]


def test_pending_roles_fill_only_after_later_catalog_publication() -> None:
    rom = _rom()

    assert (
        initialize_automatic_owned_media_selection(SimpleNamespace(), cast(Rom, rom))
        is False
    )
    assert {
        state.selection_role: state.origin for state in rom.owned_media_selection_states
    } == {
        RomOwnedMediaSelectionRole.HERO: RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING,
        RomOwnedMediaSelectionRole.LOGO: RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING,
        RomOwnedMediaSelectionRole.SCREENSHOTS: RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING,
        RomOwnedMediaSelectionRole.BACKGROUNDS: RomOwnedMediaSelectionOrigin.AUTOMATIC_PENDING,
    }

    rom.owned_media.extend(
        (
            _media(1, RomOwnedMediaRole.HERO),
            _media(2, RomOwnedMediaRole.LOGO),
            *(
                _media(media_id, RomOwnedMediaRole.SCREENSHOT)
                for media_id in range(10, 16)
            ),
            *(
                _media(media_id, RomOwnedMediaRole.ARTWORK)
                for media_id in range(20, 26)
            ),
        )
    )

    assert (
        fill_published_automatic_owned_media_selection(
            SimpleNamespace(), cast(Rom, rom)
        )
        is True
    )
    assert rom.active_owned_hero_media_id == 1
    assert rom.active_owned_logo_media_id == 2
    assert _placement_ids(rom, RomOwnedMediaSurface.OVERVIEW) == [10, 11, 12, 13, 14]
    assert _placement_ids(rom, RomOwnedMediaSurface.BACKGROUND) == [10, 20, 11, 21, 12]
    assert len(_placement_ids(rom, RomOwnedMediaSurface.BACKGROUND)) == len(
        set(_placement_ids(rom, RomOwnedMediaSurface.BACKGROUND))
    )
    assert (
        _state_origin(rom, RomOwnedMediaSelectionRole.HERO)
        is RomOwnedMediaSelectionOrigin.AUTOMATIC
    )
    assert (
        _state_origin(rom, RomOwnedMediaSelectionRole.LOGO)
        is RomOwnedMediaSelectionOrigin.AUTOMATIC
    )

    assert (
        fill_published_automatic_owned_media_selection(
            SimpleNamespace(), cast(Rom, rom)
        )
        is False
    )
    assert _placement_ids(rom, RomOwnedMediaSurface.OVERVIEW) == [10, 11, 12, 13, 14]
    assert _placement_ids(rom, RomOwnedMediaSurface.BACKGROUND) == [10, 20, 11, 21, 12]


def test_manual_roles_remain_independent_when_automatic_catalog_fills() -> None:
    rom = _rom(
        _media(1, RomOwnedMediaRole.HERO),
        _media(2, RomOwnedMediaRole.LOGO),
        *(_media(media_id, RomOwnedMediaRole.SCREENSHOT) for media_id in range(10, 16)),
        *(_media(media_id, RomOwnedMediaRole.ARTWORK) for media_id in range(20, 26)),
    )
    initialize_automatic_owned_media_selection(SimpleNamespace(), cast(Rom, rom))
    logo_state = next(
        state
        for state in rom.owned_media_selection_states
        if state.selection_role is RomOwnedMediaSelectionRole.LOGO
    )
    background_state = next(
        state
        for state in rom.owned_media_selection_states
        if state.selection_role is RomOwnedMediaSelectionRole.BACKGROUNDS
    )
    logo_state.origin = RomOwnedMediaSelectionOrigin.MANUAL
    background_state.origin = RomOwnedMediaSelectionOrigin.MANUAL
    rom.active_owned_logo_media_id = None
    rom.owned_media_placements = [
        SimpleNamespace(
            media_id=20, surface=RomOwnedMediaSurface.BACKGROUND, position=0
        )
    ]

    assert (
        fill_published_automatic_owned_media_selection(
            SimpleNamespace(), cast(Rom, rom)
        )
        is True
    )
    assert rom.active_owned_logo_media_id is None
    assert _placement_ids(rom, RomOwnedMediaSurface.BACKGROUND) == [20]
    assert rom.active_owned_hero_media_id == 1
    assert _placement_ids(rom, RomOwnedMediaSurface.OVERVIEW) == [10, 11, 12, 13, 14]
