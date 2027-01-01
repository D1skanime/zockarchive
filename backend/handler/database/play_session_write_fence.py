"""Lock old and proposed ROM owners of play-session writes."""

from sqlalchemy import inspect, select
from sqlalchemy.orm.attributes import NO_VALUE

from models.play_session import PlaySession

from .catalog_rom_fence import CatalogFenceUnavailable, lock_catalog_writer_roms


def lock_play_session_delete(session, session_id, user_id):
    """Lock only a session visible to its owner, then recheck that binding."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede play locks")
    statement = select(PlaySession.rom_id).where(
        PlaySession.id == session_id, PlaySession.user_id == user_id
    )
    with session.no_autoflush:
        before = session.execute(statement).one_or_none()
        lock_catalog_writer_roms(
            session, () if before is None or before.rom_id is None else (before.rom_id,)
        )
        after = session.execute(statement.with_for_update()).one_or_none()
        if before != after:
            raise CatalogFenceUnavailable("Play session owner changed during locking")
        return after is not None


def lock_play_session_batch(session, play_sessions):
    """Lock the complete batch in ROM order and recheck persisted owners."""
    submitted = set(play_sessions)
    pending = set(session.new) | set(session.dirty) | set(session.deleted)
    if pending - submitted or session.deleted:
        raise CatalogFenceUnavailable("Unrelated pending changes precede play locks")
    with session.no_autoflush:
        ids = {entry.id for entry in play_sessions if entry.id is not None}
        statement = (
            select(PlaySession.id, PlaySession.rom_id, PlaySession.user_id)
            .where(PlaySession.id.in_(ids))
            .order_by(PlaySession.id)
        )
        before = session.execute(statement).all()
        owners = {row.rom_id for row in before if row.rom_id is not None}
        for entry in play_sessions:
            if entry.rom_id is not None:
                owners.add(entry.rom_id)
            related = inspect(entry).attrs.rom.loaded_value
            if related is not NO_VALUE and related is not None:
                if related.id is None:
                    raise CatalogFenceUnavailable("Play session ROM must exist")
                owners.add(related.id)
        lock_catalog_writer_roms(session, owners)
        current = session.execute(statement.with_for_update()).all()
        if current != before:
            raise CatalogFenceUnavailable("Play session owner changed during locking")
