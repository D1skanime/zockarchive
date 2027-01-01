"""Coordinate save cleanup with database ownership and other owned writers."""

from sqlalchemy import select

from exceptions.storage_exceptions import MissingStorageTargetError
from handler.database import db_save_handler
from handler.database.base_handler import sync_session
from handler.database.catalog_platform_fence import lock_catalog_rom_platform
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.filesystem.owned_writer_domain import owned_writer_domain
from handler.filesystem.storage_access import OwnedDelete, open_owned_access
from handler.filesystem.storage_policy import StorageOperation, StoragePolicy
from models.assets import Save


def cleanup_owned_saves(
    rom_id, user_id, resolve_target, *, stale_target=None, slot=None, limit=None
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
                if not any(
                    resolve_target(row) == (storage, path) for row in references
                ):
                    unreferenced.append((storage, path))
        # Retain the reservation through deletion so another writer cannot reuse a path.
        for storage, path in unreferenced:
            try:
                with open_owned_access(
                    storage, StorageOperation.DELETE, path
                ) as target:
                    assert isinstance(target, OwnedDelete)
                    target.delete()
            except MissingStorageTargetError:
                pass
