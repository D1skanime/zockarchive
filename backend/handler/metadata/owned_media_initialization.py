"""Choose first display media from the already published ROM-owned catalog.

This policy never calls a provider or writes a resource. The database handler
keeps the locked mutation and durable intent record, while this module supplies
only deterministic, role-correct candidate ordering.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import cast

from PIL import Image, UnidentifiedImageError

from exceptions.storage_exceptions import StorageResolutionError
from models.rom import Rom, RomOwnedMedia, RomOwnedMediaRole, RomOwnedMediaState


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


def _has_decoded_animation(media: RomOwnedMedia) -> bool:
    """Accept animation only from an already published, decodable owned asset.

    MIME and the media decoder are trusted publication facts. Provider URLs,
    labels, and filename suffixes are intentionally not selection signals.
    A failed local read fails closed to the ordinary stable ordering.
    """
    if not media.owned_path:
        return False
    if media.mime_type == "video/webm":
        # Hero-only WebM reaches owned storage only after libmagic validation.
        return True
    if not media.mime_type.startswith("image/"):
        return False
    try:
        from handler.filesystem import storage_composition
        from handler.filesystem.storage_access import OwnedRead, open_owned_access
        from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation

        storage = storage_composition.owned[OwnedStorageKind.RESOURCES]
        access = cast(
            OwnedRead,
            open_owned_access(storage, StorageOperation.READ, media.owned_path),
        )
        with access:
            with os.fdopen(os.dup(access.fileno()), "rb") as image_file:
                with Image.open(image_file) as image:
                    return bool(getattr(image, "is_animated", False)) and (
                        int(getattr(image, "n_frames", 1)) > 1
                    )
    except (OSError, StorageResolutionError, UnidentifiedImageError, ValueError):
        return False


def _hero_ids(rom: Rom) -> list[int]:
    """Prefer actual animation, then retain deterministic owned-media ordering."""
    heroes = [
        media
        for media in rom.owned_media
        if media.role is RomOwnedMediaRole.HERO
        and media.state is RomOwnedMediaState.ACTIVE
        and not media.operator_suppressed
        and media.owned_path
    ]
    heroes.sort(key=lambda media: (not _has_decoded_animation(media), media.id))
    return [media.id for media in heroes]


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
    hero_ids = _hero_ids(rom)
    logo_ids = _eligible_ids(rom, {RomOwnedMediaRole.LOGO})
    screenshot_ids = _eligible_ids(rom, {RomOwnedMediaRole.SCREENSHOT})
    artwork_ids = _eligible_ids(rom, {RomOwnedMediaRole.ARTWORK})
    return InitialOwnedMediaSelection(
        hero_id=hero_ids[0] if hero_ids else None,
        logo_id=logo_ids[0] if logo_ids else None,
        screenshot_ids=screenshot_ids[:5],
        background_ids=_interleave(artwork_ids, screenshot_ids)[:5],
    )
