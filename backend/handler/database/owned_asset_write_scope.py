"""Reject cross-user aliases before writing a shared canonical asset path."""

from sqlalchemy import select

from handler.database.catalog_rom_fence import CatalogFenceUnavailable


def require_private_asset_target(
    session, model, rom, user_id, filename, path, canonical_path
):
    """ROM lock must already be held; retain existing paths, reject collisions."""
    emulators = session.scalars(
        select(model.emulator).where(
            model.rom_id == rom.id,
            model.user_id != user_id,
            model.file_name == filename,
        )
    ).all()
    if any(canonical_path(rom, filename, emulator) == path for emulator in emulators):
        raise CatalogFenceUnavailable("Canonical file is associated with another user")
