"""Lock asset owners before relationship changes."""

from sqlalchemy import inspect
from sqlalchemy.orm.attributes import NO_VALUE

from .catalog_rom_fence import (
    CatalogFenceUnavailable,
    lock_catalog_writer_relation,
    lock_catalog_writer_roms,
)


def lock_asset_write(session, model, asset_id=None, owner_id=None, extra_owners=()):
    """Recheck persisted ownership after acquiring old and proposed ROM locks."""
    owners = tuple(extra_owners) + (() if owner_id is None else (owner_id,))
    if asset_id is None:
        lock_catalog_writer_roms(session, owners)
        return
    lock_catalog_writer_relation(
        session,
        relation_table=model.__table__,
        key_column=model.__table__.c.id,
        owner_column=model.__table__.c.rom_id,
        relation_key=asset_id,
        new_owner_ids=owners,
    )


def lock_asset_merge(session, asset):
    """Include explicit relationship assignment when determining the new owner."""
    related = inspect(asset).attrs.rom.loaded_value
    owner_id = asset.rom_id
    if related is not NO_VALUE and related is not None:
        if related.id is None:
            raise CatalogFenceUnavailable("Asset owner must exist")
        lock_asset_write(session, type(asset), asset.id, owner_id, (related.id,))
    else:
        lock_asset_write(session, type(asset), asset.id, owner_id)
