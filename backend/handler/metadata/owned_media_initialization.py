"""Choose first display media from the already published ROM-owned catalog.

This policy never calls a provider or writes a resource. The database handler
keeps the locked mutation and durable intent record, while this module supplies
only deterministic, role-correct candidate ordering.
"""

from __future__ import annotations

from dataclasses import dataclass

from models.rom import Rom, RomOwnedMediaRole, RomOwnedMediaState


@dataclass(frozen=True)
class InitialOwnedMediaSelection:
    """Candidate identifiers for one atomic first-selection mutation."""

    hero_id: int | None
    logo_id: int | None
    screenshot_ids: list[int]
    background_ids: list[int]


def _eligible_ids(rom: Rom, roles: set[RomOwnedMediaRole]) -> list[int]:
    return [
        media.id
        for media in sorted(rom.owned_media, key=lambda media: media.id)
        if media.role in roles
        and media.state is RomOwnedMediaState.ACTIVE
        and not media.operator_suppressed
        and media.owned_path
    ]


def _interleave(artwork_ids: list[int], screenshot_ids: list[int]) -> list[int]:
    """Alternate categories while retaining stable catalog ordering in each."""
    if not artwork_ids or not screenshot_ids:
        return artwork_ids or screenshot_ids
    first, second = (
        (artwork_ids, screenshot_ids)
        if artwork_ids[0] <= screenshot_ids[0]
        else (screenshot_ids, artwork_ids)
    )
    mixed: list[int] = []
    for index in range(max(len(first), len(second))):
        if index < len(first):
            mixed.append(first[index])
        if index < len(second):
            mixed.append(second[index])
    return mixed


def select_initial_owned_media(rom: Rom) -> InitialOwnedMediaSelection:
    """Return bounded candidates from only valid, active media owned by ``rom``."""
    hero_ids = _eligible_ids(rom, {RomOwnedMediaRole.HERO})
    logo_ids = _eligible_ids(rom, {RomOwnedMediaRole.LOGO})
    screenshot_ids = _eligible_ids(rom, {RomOwnedMediaRole.SCREENSHOT})
    artwork_ids = _eligible_ids(rom, {RomOwnedMediaRole.ARTWORK})
    return InitialOwnedMediaSelection(
        hero_id=hero_ids[0] if hero_ids else None,
        logo_id=logo_ids[0] if logo_ids else None,
        screenshot_ids=screenshot_ids[:5],
        background_ids=_interleave(artwork_ids, screenshot_ids)[:5],
    )
