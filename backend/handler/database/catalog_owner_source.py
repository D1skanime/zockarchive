"""Fence a catalog removal before locking its ROM row."""

from sqlalchemy import select

from handler.database.catalog_platform_fence import (
    lock_catalog_platforms,
    lock_catalog_storage_roots,
)
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.database.catalog_source_fence import (
    lock_catalog_sources,
    logical_source_identity,
    physical_source_identity,
)
from models.rom import Rom, RomSourceDirectoryIdentity


def removal_read_committed(func):
    func._read_committed_when = lambda args, kwargs: True
    return func


def _snapshot(session, rom_id):
    owner = session.execute(
        select(Rom.platform_id, Rom.fs_source_key, Rom.incarnation_token).where(
            Rom.id == rom_id
        )
    ).one_or_none()
    physical = session.execute(
        select(
            RomSourceDirectoryIdentity.storage_root_id,
            RomSourceDirectoryIdentity.device,
            RomSourceDirectoryIdentity.inode,
        ).where(RomSourceDirectoryIdentity.rom_id == rom_id)
    ).one_or_none()
    return owner, physical


def lock_removal_source(session, rom_id):
    """Recheck owner and descriptor after acquiring its identity locks."""
    with session.no_autoflush:
        before, physical = _snapshot(session, rom_id)
        if before is None:
            return
        platform_id, key, _incarnation = before
        identities = {logical_source_identity(platform_id, key)}
        if physical is not None:
            identities.add(physical_source_identity(*physical))
        held = session.info.get("catalog_locked_sources", set())
        if not identities.issubset(held):
            if session.new or session.dirty or session.deleted:
                raise CatalogFenceUnavailable(
                    "Removal source must be locked before changes"
                )
            if not lock_catalog_platforms(session, (platform_id,)):
                raise CatalogFenceUnavailable("Removal platform is missing")
            if physical is not None and not lock_catalog_storage_roots(
                session, (physical[0],)
            ):
                raise CatalogFenceUnavailable("Removal source root is missing")
            lock_catalog_sources(session, identities)
        if _snapshot(session, rom_id) != (before, physical):
            raise CatalogFenceUnavailable("Removal source changed while locking")
