"""Transaction fence for file-owned soundtrack metadata."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.database.catalog_rom_fence import (
    CatalogFenceUnavailable,
    lock_catalog_writer_roms,
)
from models.rom import RomFile, TrackMeta


def lock_track_owners(
    session: Session, file_id: int, proposed_owner: int | None = None
) -> int | None:
    """Resolve both owners and recheck them after ordered parent locks."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede track owner locks")
    file_owner_query = select(RomFile.rom_id).where(RomFile.id == file_id)
    track_owner_query = select(TrackMeta.rom_id).where(TrackMeta.rom_file_id == file_id)
    with session.no_autoflush:
        file_owner = session.scalar(file_owner_query)
        track_owner = session.scalar(track_owner_query)
        owners = {
            owner
            for owner in (file_owner, track_owner, proposed_owner)
            if owner is not None
        }
        lock_catalog_writer_roms(session, owners)
        current_file = session.scalar(file_owner_query.with_for_update())
        current_track = session.scalar(track_owner_query.with_for_update())
        if (current_file, current_track) != (file_owner, track_owner):
            raise CatalogFenceUnavailable("Track ownership changed during locking")
        if current_track is not None and current_track != current_file:
            raise CatalogFenceUnavailable("Track and file owners differ")
        if proposed_owner is not None and current_file != proposed_owner:
            raise CatalogFenceUnavailable("Track owner does not match file owner")
    return current_file
