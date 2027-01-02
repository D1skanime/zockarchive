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
    func._owned_writer_shared_when = lambda args, kwargs: True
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
            if not lock_catalog_platforms(session, (platform_id,), shared=True):
                raise CatalogFenceUnavailable("Removal platform is missing")
            if physical is not None and not lock_catalog_storage_roots(
                session, (physical[0],), shared=True
            ):
                raise CatalogFenceUnavailable("Removal source root is missing")
            lock_catalog_sources(session, identities)
        current = _snapshot(session, rom_id)
        if current[0] is not None and current != (before, physical):
            raise CatalogFenceUnavailable("Removal source changed while locking")


def lock_owner_sources(session, rom_ids):
    """Reserve all source identities before locking a group of ROM owners."""
    with session.no_autoflush:
        snapshots = {
            rom_id: _snapshot(session, rom_id) for rom_id in sorted(set(rom_ids))
        }
        owners = [owner for owner, _ in snapshots.values() if owner is not None]
        platforms = {owner[0] for owner in owners}
        roots = {
            physical[0] for _, physical in snapshots.values() if physical is not None
        }
        shared_platforms = session.info.get("catalog_shared_platforms", set())
        shared_roots = session.info.get("catalog_shared_storage_roots", set())
        locked_platforms = lock_catalog_platforms(
            session, platforms, shared=bool(platforms & shared_platforms)
        )
        if set(locked_platforms) != platforms:
            raise CatalogFenceUnavailable("Owner platform is missing")
        locked_roots = lock_catalog_storage_roots(
            session, roots, shared=bool(roots & shared_roots)
        )
        if set(locked_roots) != roots:
            raise CatalogFenceUnavailable("Owner storage root is missing")
        identities = {logical_source_identity(owner[0], owner[1]) for owner in owners}
        identities.update(
            physical_source_identity(*physical)
            for _, physical in snapshots.values()
            if physical is not None
        )
        if identities:
            lock_catalog_sources(session, identities)
        if any(
            _snapshot(session, rom_id) != snapshot
            for rom_id, snapshot in snapshots.items()
        ):
            raise CatalogFenceUnavailable("Owner source changed while locking")
