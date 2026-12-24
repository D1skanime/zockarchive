"""Small pure helpers shared by owned-media placement selection mutations."""

from models.rom import Rom, RomOwnedMediaSelectionRole, RomOwnedMediaSurface


def has_placement(rom: Rom, surface: RomOwnedMediaSurface) -> bool:
    """Return whether a gallery surface already has a chosen media item."""
    return any(item.surface is surface for item in rom.owned_media_placements)


def selection_role_for_surface(
    surface: RomOwnedMediaSurface,
) -> RomOwnedMediaSelectionRole | None:
    """Map selection-capable gallery surfaces to their durable intent role."""
    if surface is RomOwnedMediaSurface.OVERVIEW:
        return RomOwnedMediaSelectionRole.SCREENSHOTS
    if surface is RomOwnedMediaSurface.BACKGROUND:
        return RomOwnedMediaSelectionRole.BACKGROUNDS
    return None
