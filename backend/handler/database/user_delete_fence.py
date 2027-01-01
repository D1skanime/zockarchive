"""Resolve ROMs affected by user-owned rows and cascading user deletion."""

from sqlalchemy import or_, select

from models.assets import Save, Screenshot, State
from models.collection import Collection, CollectionRom, SmartCollection
from models.device import Device
from models.device_save_sync import DeviceSaveSync
from models.download_manifest import DownloadManifest
from models.download_transfer import DownloadOrder, DownloadTransferSession
from models.music import MusicFavoriteTrack, MusicPlaylist, MusicPlaylistTrack
from models.permission import HiddenEntity, PermEntity
from models.play_session import PlaySession
from models.rom import RomComponent, RomComponentNote, RomFile, RomNote, RomUser
from models.save_backup import SaveBackup
from models.sync_session import SyncSession
from models.user import User

from .catalog_rom_fence import CatalogFenceUnavailable, lock_catalog_writer_roms


def _owners(session, user_id, *, current=False):
    statements = [
        select(model.rom_id).where(model.user_id == user_id)
        for model in (
            RomUser,
            RomNote,
            Save,
            State,
            Screenshot,
            SaveBackup,
            DownloadManifest,
            DownloadTransferSession,
            DownloadOrder,
            PlaySession,
        )
    ]
    statements.extend(
        (
            select(CollectionRom.rom_id)
            .join(Collection)
            .where(Collection.user_id == user_id),
            select(RomComponent.rom_id)
            .join(RomComponentNote)
            .where(RomComponentNote.user_id == user_id),
            select(Save.rom_id)
            .join(DeviceSaveSync)
            .join(Device)
            .where(Device.user_id == user_id),
            select(Save.rom_id)
            .join(Device, Save.origin_device_id == Device.id)
            .where(Device.user_id == user_id),
            select(PlaySession.rom_id)
            .join(Device, PlaySession.device_id == Device.id)
            .where(Device.user_id == user_id),
            select(PlaySession.rom_id)
            .join(SyncSession, PlaySession.sync_session_id == SyncSession.id)
            .join(Device, SyncSession.device_id == Device.id)
            .where(Device.user_id == user_id),
            select(PlaySession.rom_id)
            .join(SyncSession, PlaySession.sync_session_id == SyncSession.id)
            .where(SyncSession.user_id == user_id),
            select(SaveBackup.rom_id)
            .join(RomNote, SaveBackup.note_id == RomNote.id)
            .where(RomNote.user_id == user_id),
            select(RomFile.rom_id)
            .join(MusicFavoriteTrack, MusicFavoriteTrack.rom_file_id == RomFile.id)
            .where(MusicFavoriteTrack.user_id == user_id),
            select(RomFile.rom_id)
            .join(MusicPlaylistTrack, MusicPlaylistTrack.rom_file_id == RomFile.id)
            .join(MusicPlaylist, MusicPlaylist.id == MusicPlaylistTrack.playlist_id)
            .where(MusicPlaylist.user_id == user_id),
            select(HiddenEntity.entity_id).where(
                HiddenEntity.user_id == user_id,
                HiddenEntity.entity == PermEntity.ROMS,
                HiddenEntity.entity_id > 0,
            ),
        )
    )
    owners: set[int] = set()
    for statement in statements:
        if current:
            statement = statement.with_for_update()
        owners.update(
            owner for owner in session.scalars(statement) if owner is not None
        )
    smart = select(SmartCollection.rom_ids).where(SmartCollection.user_id == user_id)
    if current:
        smart = smart.with_for_update()
    for ids in session.scalars(smart):
        owners.update(
            value for value in (ids or []) if type(value) is int and value > 0
        )
    return owners


def lock_user_delete(session, user_id):
    """Lock known owners, then the cascade root and recheck current owners."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede user cascade locks")
    with session.no_autoflush:
        before = _owners(session, user_id)
        lock_catalog_writer_roms(session, before)
        session.scalar(select(User.id).where(User.id == user_id).with_for_update())
        # Lock empty collections and devices too, preventing additions after recheck.
        session.scalars(
            select(Collection.id)
            .where(Collection.user_id == user_id)
            .order_by(Collection.id)
            .with_for_update()
        ).all()
        session.scalars(
            select(Device.id)
            .where(Device.user_id == user_id)
            .order_by(Device.id)
            .with_for_update()
        ).all()
        session.scalars(
            select(MusicPlaylist.id)
            .where(MusicPlaylist.user_id == user_id)
            .order_by(MusicPlaylist.id)
            .with_for_update()
        ).all()
        session.scalars(
            select(SyncSession.id)
            .where(
                or_(
                    SyncSession.user_id == user_id,
                    SyncSession.device_id.in_(
                        select(Device.id).where(Device.user_id == user_id)
                    ),
                )
            )
            .order_by(SyncSession.id)
            .with_for_update()
        ).all()
        if _owners(session, user_id, current=True) != before:
            raise CatalogFenceUnavailable("User cascade owners changed during locking")
