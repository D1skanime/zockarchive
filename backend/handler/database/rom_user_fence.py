"""Transaction-owned owner resolution for ROM user updates."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.rom import Rom, RomUser, SiblingRom

from .catalog_platform_fence import lock_catalog_platforms
from .catalog_rom_fence import CatalogFenceUnavailable, lock_catalog_writer_roms


def sibling_read_committed(func):
    """Mark owned sibling updates for isolation setup before their first SQL."""

    def requires_isolation(args, kwargs):
        data = kwargs.get("data", args[2] if len(args) > 2 else {})
        return bool(data.get("is_main_sibling", False))

    func._read_committed_when = requires_isolation
    return func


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


def lock_main_sibling_update(session: Session, user_row_id: int, data: dict):
    """Lock platform and ROM scopes before reading a current sibling set."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede sibling locks")
    connection = session.connection()
    if connection.get_isolation_level() != "READ COMMITTED":
        raise CatalogFenceUnavailable("Sibling updates require READ COMMITTED")
    owner_query = select(RomUser.rom_id, RomUser.user_id).where(
        RomUser.id == user_row_id
    )
    with session.no_autoflush:
        before = session.execute(owner_query).one_or_none()
        if before is None:
            return None
        new_owner = data.get("rom_id", before.rom_id)
        owner_ids = {before.rom_id, new_owner}
        platform_rows = dict(
            session.execute(
                select(Rom.id, Rom.platform_id).where(Rom.id.in_(owner_ids))
            ).all()
        )
        if set(platform_rows) != owner_ids:
            raise CatalogFenceUnavailable("ROM user owner is missing")
        platform_ids = set(platform_rows.values())
        if set(lock_catalog_platforms(session, platform_ids)) != platform_ids:
            raise CatalogFenceUnavailable("ROM user platform is missing")
        current_platforms = dict(
            session.execute(
                select(Rom.id, Rom.platform_id).where(Rom.id.in_(owner_ids))
            ).all()
        )
        if current_platforms != platform_rows:
            raise CatalogFenceUnavailable("ROM platform changed during locking")
        sibling_query = select(SiblingRom.sibling_rom_id).where(
            SiblingRom.rom_id == new_owner
        )
        siblings = set(session.scalars(sibling_query).all())
        requested = owner_ids | siblings
        if set(lock_catalog_writer_roms(session, requested)) != requested:
            raise CatalogFenceUnavailable("Sibling owner is missing")
        current_siblings = set(session.scalars(sibling_query.with_for_update()).all())
        if current_siblings != siblings:
            raise CatalogFenceUnavailable("Sibling membership changed during locking")
        current = session.execute(owner_query.with_for_update()).one_or_none()
        current_platforms = dict(
            session.execute(
                select(Rom.id, Rom.platform_id)
                .where(Rom.id.in_(owner_ids))
                .with_for_update()
            ).all()
        )
        if current != before or current_platforms != platform_rows:
            raise CatalogFenceUnavailable("ROM user scope changed during locking")
        return data.get("user_id", before.user_id), siblings
