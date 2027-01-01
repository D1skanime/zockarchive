from typing import TypeVar

from fastapi import Request

from endpoints.responses.collection import (
    CollectionSchema,
    SmartCollectionSchema,
    VirtualCollectionSchema,
)
from handler.auth.dependencies import get_permissions
from handler.database import db_rom_handler
from handler.database.catalog_visibility import is_public_catalog_rom

CollectionSchemaT = TypeVar(
    "CollectionSchemaT",
    CollectionSchema,
    VirtualCollectionSchema,
    SmartCollectionSchema,
)


def _hide_collection_roms(
    schemas: list[CollectionSchemaT], request: Request
) -> list[CollectionSchemaT]:
    """Drop hidden roms from each collection's `rom_ids`/`rom_count` for the caller.

    Without this a collection leaks the ids (and inflated count) of roms hidden
    from the user via the opt-out visibility model.
    """
    if not schemas:
        return schemas
    all_ids = {rid for s in schemas for rid in s.rom_ids}
    catalog_hidden = {rid for rid in all_ids if not is_public_catalog_rom(rid)}
    hidden = set(catalog_hidden)
    if request.user.is_authenticated:
        perms = get_permissions(request)
        if not perms.is_admin and (perms.hidden_platform_ids or perms.hidden_rom_ids):
            hidden.update(
                db_rom_handler.get_hidden_rom_ids_among(
                    list(all_ids),
                    list(perms.hidden_platform_ids),
                    list(perms.hidden_rom_ids),
                )
            )
    if not hidden:
        return schemas
    for s in schemas:
        visible = set(s.rom_ids) - hidden
        if len(visible) != len(s.rom_ids):
            if set(s.rom_ids) & catalog_hidden:
                s.path_covers_small = []
                s.path_covers_large = []
            s.rom_ids = visible
            s.rom_count = len(visible)
    return schemas


def _virtual_visibility_options(request: Request) -> dict:
    """Apply caller visibility before virtual groups and covers are built."""
    if not request.user.is_authenticated:
        return {}
    permissions = get_permissions(request)
    if permissions.is_admin:
        return {}
    return {
        "hidden_platform_ids": list(permissions.hidden_platform_ids),
        "hidden_rom_ids": list(permissions.hidden_rom_ids),
    }
