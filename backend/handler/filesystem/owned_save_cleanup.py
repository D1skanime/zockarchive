"""Coordinate save cleanup with database ownership and other owned writers."""

import os

from sqlalchemy import select

from exceptions.storage_exceptions import MissingStorageTargetError
from handler.database import db_save_handler
from handler.database.base_handler import sync_session
from handler.database.catalog_platform_fence import lock_catalog_rom_platform
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.filesystem.gallery_upload_rollback import _version
from handler.filesystem.owned_writer_domain import owned_writer_domain
from handler.filesystem.storage_access import OwnedDelete, OwnedRead, open_owned_access
from handler.filesystem.storage_policy import StorageOperation, StoragePolicy
from models.assets import Save


def snapshot_cleanup_target(save, resolve_target):
    """Capture the existing file identity before the new publication."""
    storage, path = resolve_target(save)
    try:
        with open_owned_access(storage, StorageOperation.READ, path) as source:
            assert isinstance(source, OwnedRead)
            return storage, path, _version(os.fstat(source.fileno()))
    except MissingStorageTargetError:
        return None


def cleanup_owned_saves(
    rom_id,
    user_id,
    resolve_target,
    *,
    stale_evidence=None,
    stale_owner_id=None,
    slot=None,
    limit=None,
):
    """Delete obsolete rows first, then unreferenced owned files under one reservation.

    A failed or indeterminate database commit never deletes the corresponding file.
    A process failure after commit may leave an orphan for later reconciliation.
    """
    with owned_writer_domain():
        with sync_session.begin() as session:
            if session.get_bind().dialect.name in {"postgresql", "mysql", "mariadb"}:
                session.connection(
                    execution_options={"isolation_level": "READ COMMITTED"}
                )
            if lock_catalog_rom_platform(session, rom_id) is None:
                raise CatalogFenceUnavailable("ROM disappeared before save cleanup")
            stale_target = stale_evidence[:2] if stale_evidence else None
            paths = {stale_target} if stale_target else set()
            if slot and limit is not None:
                saves = db_save_handler.get_saves(
                    user_id=user_id,
                    rom_id=rom_id,
                    slot=slot,
                    order_by="updated_at",
                    session=session,
                )
                for save in saves[limit:]:
                    paths.add(resolve_target(save))
                    db_save_handler.delete_save(save.id, session=session)
            unreferenced = []
            for storage, path in sorted(
                paths, key=lambda target: (target[0].storage_id, target[1])
            ):
                StoragePolicy.authorize(StorageOperation.DELETE, storage)
                _, filename = path.rsplit("/", 1)
                references = (
                    session.scalars(select(Save).where(Save.file_name == filename))
                    .unique()
                    .all()
                )
                ambiguous = stale_target == (storage, path) and any(
                    row.id != stale_owner_id
                    and f"{row.file_path}/{row.file_name}" == path
                    for row in references
                )
                if not ambiguous and not any(
                    resolve_target(row) == (storage, path) for row in references
                ):
                    unreferenced.append((storage, path))
        # Retain the reservation through deletion so another writer cannot reuse a path.
        for storage, path in unreferenced:
            try:
                if stale_target == (storage, path):
                    with open_owned_access(
                        storage, StorageOperation.READ, path
                    ) as source:
                        assert isinstance(source, OwnedRead)
                        if _version(os.fstat(source.fileno())) != stale_evidence[2]:
                            continue
                with open_owned_access(
                    storage, StorageOperation.DELETE, path
                ) as target:
                    assert isinstance(target, OwnedDelete)
                    target.delete()
            except MissingStorageTargetError:
                pass
