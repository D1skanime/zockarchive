"""Transaction-owned owner resolution for ROM user updates."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.rom import RomUser

from .catalog_rom_fence import CatalogFenceUnavailable, lock_catalog_writer_roms


def lock_rom_user_update(session: Session, user_row_id: int, data: dict):
    """Lock current and proposed ROM owners and recheck the user relation."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede owner locks")

    owner_query = select(RomUser.rom_id, RomUser.user_id).where(
        RomUser.id == user_row_id
    )
    with session.no_autoflush:
        before = session.execute(owner_query).one_or_none()
        if before is None:
            return None

        new_owner = data.get("rom_id", before.rom_id)
        requested = {before.rom_id, new_owner}
        if set(lock_catalog_writer_roms(session, requested)) != requested:
            raise CatalogFenceUnavailable("ROM user owner is missing")

        current = session.execute(owner_query.with_for_update()).one_or_none()
        if current != before:
            raise CatalogFenceUnavailable("ROM user owner changed during locking")
        return new_owner
