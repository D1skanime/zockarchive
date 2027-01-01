"""Protect the ROM owners of device/save links during sync mutations."""

from sqlalchemy import select

from models.assets import Save
from models.device import Device
from models.device_save_sync import DeviceSaveSync
from models.play_session import PlaySession
from models.sync_session import SyncSession

from .catalog_rom_fence import CatalogFenceUnavailable, lock_catalog_writer_roms


def lock_device_sync_write(session, device_id, save_id=None, *, user_id=None):
    """Lock owners first, then the device and current save relations.

    For a device-wide delete the device row serializes the cooperating writers
    and a current read detects any owners added before the row was acquired.
    """
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede device sync locks")
    with session.no_autoflush:
        owner_statement = select(Device.id).where(
            Device.id == device_id, Device.user_id == user_id
        )
        if user_id is not None and session.scalar(owner_statement) is None:
            return False
        if save_id is None:
            statement = (
                select(DeviceSaveSync.save_id, Save.rom_id)
                .join(Save, Save.id == DeviceSaveSync.save_id)
                .where(DeviceSaveSync.device_id == device_id)
                .order_by(DeviceSaveSync.save_id)
            )
        else:
            statement = select(Save.id, Save.rom_id).where(Save.id == save_id)
        statements = [statement]
        if save_id is None:
            statements.extend(
                (
                    select(Save.id, Save.rom_id)
                    .where(Save.origin_device_id == device_id)
                    .order_by(Save.id),
                    select(PlaySession.id, PlaySession.rom_id)
                    .where(PlaySession.device_id == device_id)
                    .order_by(PlaySession.id),
                    select(PlaySession.id, PlaySession.rom_id)
                    .join(SyncSession, PlaySession.sync_session_id == SyncSession.id)
                    .where(SyncSession.device_id == device_id)
                    .order_by(PlaySession.id),
                )
            )
        before = [session.execute(query).all() for query in statements]
        lock_catalog_writer_roms(
            session, (row.rom_id for rows in before for row in rows if row.rom_id)
        )
        locked_device = session.scalar(
            select(Device.id).where(Device.id == device_id).with_for_update()
        )
        if user_id is not None and (
            locked_device is None
            or session.scalar(owner_statement.with_for_update()) is None
        ):
            raise CatalogFenceUnavailable("Device owner changed during locking")
        if save_id is None:
            session.scalars(
                select(SyncSession.id)
                .where(SyncSession.device_id == device_id)
                .order_by(SyncSession.id)
                .with_for_update()
            ).all()
        after = [session.execute(query.with_for_update()).all() for query in statements]
        if before != after:
            raise CatalogFenceUnavailable("Device sync owners changed during locking")
        return True
