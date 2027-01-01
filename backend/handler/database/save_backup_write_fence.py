"""Resolve backup and linked note owners before changing either relation."""

from sqlalchemy import inspect, select
from sqlalchemy.orm.attributes import NO_VALUE

from models.rom import RomNote
from models.save_backup import SaveBackup

from .catalog_rom_fence import CatalogFenceUnavailable, lock_catalog_writer_roms


def lock_backup_write(session, backup_id=None, owner_id=None, note_id=None):
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede backup locks")
    backup_stmt = select(SaveBackup.rom_id, SaveBackup.note_id).where(
        SaveBackup.id == backup_id
    )
    with session.no_autoflush:
        before = session.execute(backup_stmt).one_or_none() if backup_id else None
        note_ids = {
            value for value in (note_id, before.note_id if before else None) if value
        }
        note_stmt = (
            select(RomNote.id, RomNote.rom_id)
            .where(RomNote.id.in_(note_ids))
            .order_by(RomNote.id)
        )
        notes = session.execute(note_stmt).all()
        references_stmt = (
            select(SaveBackup.id, SaveBackup.rom_id)
            .where(SaveBackup.note_id.in_(note_ids))
            .order_by(SaveBackup.id)
        )
        references = session.execute(references_stmt).all()
        owners = {
            value for value in (owner_id, before.rom_id if before else None) if value
        }
        owners.update(row.rom_id for row in notes if row.rom_id)
        owners.update(row.rom_id for row in references if row.rom_id)
        lock_catalog_writer_roms(session, owners)
        current = (
            session.execute(backup_stmt.with_for_update()).one_or_none()
            if backup_id
            else None
        )
        current_notes = session.execute(note_stmt.with_for_update()).all()
        current_references = session.execute(references_stmt.with_for_update()).all()
        if (
            before != current
            or notes != current_notes
            or references != current_references
        ):
            raise CatalogFenceUnavailable("Backup or note owner changed during locking")


def lock_new_backup(session, backup):
    related = inspect(backup).attrs.rom.loaded_value
    owner_id = backup.rom_id
    if related is not NO_VALUE and related is not None:
        if related.id is None or (owner_id is not None and owner_id != related.id):
            raise CatalogFenceUnavailable("Backup owner is ambiguous")
        owner_id = related.id
    lock_backup_write(session, owner_id=owner_id, note_id=backup.note_id)
