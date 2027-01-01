import json
from datetime import datetime
from importlib import import_module
from io import BytesIO
from typing import Annotated, TypeVar

from fastapi import File, Form, HTTPException, Query, Request, UploadFile, status

from decorators.auth import protected_route
from endpoints.collection_router import router as router
from endpoints.responses.collection import (
    CollectionSchema,
    SmartCollectionSchema,
    VirtualCollectionSchema,
)
from endpoints.storage_policy import authorize_api_storage_operation
from exceptions.endpoint_exceptions import (
    CollectionAlreadyExistsException,
    CollectionNotFoundInDatabaseException,
    CollectionPermissionError,
)
from handler.auth.constants import Scope
from handler.auth.dependencies import get_permissions
from handler.database import db_collection_handler, db_rom_handler
from handler.database.catalog_visibility import is_public_catalog_rom
from handler.filesystem import fs_resource_handler, storage_composition
from handler.filesystem.assets_handler import validate_image_upload
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation
from logger.logger import log
from models.collection import (
    Collection,
    SmartCollection,
    VirtualCollection,
)
from utils.validation import ValidationError

COLLECTION_ARTWORK_FILE = File(default=None, description="Collection artwork file.")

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


@protected_route(router.post, "", [Scope.COLLECTIONS_WRITE])
async def add_collection(
    request: Request,
    is_public: bool | None = None,
    is_favorite: bool | None = None,
    artwork: UploadFile | None = COLLECTION_ARTWORK_FILE,
    name: str = Form(default=""),
    description: str = Form(default=""),
    url_cover: str = Form(
        default="", description="Remote URL to fetch and use as cover artwork."
    ),
) -> CollectionSchema:
    authorize_api_storage_operation(
        StorageOperation.COVER_WRITE,
        storage_composition.owned[OwnedStorageKind.RESOURCES],
    )

    """Create collection endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        CollectionSchema: Just created collection
    """
    cleaned_data = {
        "name": name,
        "description": description,
        "url_cover": url_cover,
        "is_public": is_public or False,
        "is_favorite": is_favorite or False,
        "user_id": request.user.id,
    }

    db_collection = db_collection_handler.get_collection_by_name(
        cleaned_data["name"], request.user.id
    )

    if db_collection:
        raise CollectionAlreadyExistsException(cleaned_data["name"])

    _added_collection = db_collection_handler.add_collection(Collection(**cleaned_data))

    try:
        if artwork is not None and artwork.filename is not None:
            file_ext = validate_image_upload(artwork, label="Artwork")
            artwork_content = BytesIO(await artwork.read())
            (
                path_cover_l,
                path_cover_s,
            ) = await fs_resource_handler.store_artwork(
                _added_collection, artwork_content, file_ext
            )
        else:
            path_cover_s, path_cover_l = await fs_resource_handler.get_cover(
                entity=_added_collection,
                overwrite=True,
                url_cover=_added_collection.url_cover,
            )
    except ValidationError as e:
        log.error(f"Invalid cover URL in add_collection: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e)) from e

    _added_collection.path_cover_s = path_cover_s
    _added_collection.path_cover_l = path_cover_l

    # Update the collection with the cover path and update database
    created_collection = db_collection_handler.update_collection(
        _added_collection.id,
        {
            "path_cover_s": path_cover_s,
            "path_cover_l": path_cover_l,
        },
    )

    return CollectionSchema.model_validate(created_collection)


@protected_route(router.post, "/smart", [Scope.COLLECTIONS_WRITE])
async def add_smart_collection(
    request: Request,
    is_public: bool | None = None,
    name: str = Form(default=""),
    description: str = Form(default=""),
    filter_criteria: str = Form(
        default="{}",
        description="Smart collection filters as a JSON string.",
    ),
) -> SmartCollectionSchema:
    """Create smart collection endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        SmartCollectionSchema: Just created smart collection
    """
    # Parse filter criteria from JSON string
    try:
        parsed_filter_criteria = json.loads(filter_criteria)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON for filter_criteria field",
        ) from e

    cleaned_data = {
        "name": name,
        "description": description,
        "filter_criteria": parsed_filter_criteria,
        "is_public": is_public if is_public is not None else False,
        "user_id": request.user.id,
    }

    db_smart_collection = db_collection_handler.get_smart_collection_by_name(
        cleaned_data["name"], request.user.id
    )

    if db_smart_collection:
        raise CollectionAlreadyExistsException(cleaned_data["name"])

    created_smart_collection = db_collection_handler.add_smart_collection(
        SmartCollection(**cleaned_data)
    )

    smart_collection = (
        db_collection_handler.refresh_smart_collection(created_smart_collection.id)
        or created_smart_collection
    )

    return SmartCollectionSchema.model_validate(smart_collection)


@protected_route(router.get, "", [Scope.COLLECTIONS_READ])
def get_collections(
    request: Request,
    updated_after: Annotated[
        datetime | None,
        Query(
            description="Filter collections updated after this datetime (ISO 8601 format with timezone information)."
        ),
    ] = None,
) -> list[CollectionSchema]:
    """Get collections endpoint

    Args:
        request (Request): Fastapi Request object
        updated_after: Filter collections updated after this datetime

    Returns:
        list[CollectionSchema]: List of collections
    """

    collections = db_collection_handler.get_collections(updated_after=updated_after)

    return _hide_collection_roms(
        CollectionSchema.for_user(request.user.id, collections), request
    )


@protected_route(router.get, "/identifiers", [Scope.COLLECTIONS_READ])
def get_collection_identifiers(
    request: Request,
) -> list[int]:
    """Get collections identifiers endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        list[int]: List of collection IDs
    """

    collections = db_collection_handler.get_collections(
        only_fields=[
            Collection.id,
            Collection.name,
            Collection.user_id,
            Collection.is_public,
        ],
    )

    return [c.id for c in collections if c.user_id == request.user.id or c.is_public]


@protected_route(router.get, "/virtual", [Scope.COLLECTIONS_READ])
def get_virtual_collections(
    request: Request,
    type: str,
    limit: int | None = None,
) -> list[VirtualCollectionSchema]:
    """Get virtual collections endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        list[VirtualCollectionSchema]: List of virtual collections
    """

    virtual_collections = db_collection_handler.get_virtual_collections(
        type=type, limit=limit, **_virtual_visibility_options(request)
    )

    return _hide_collection_roms(
        [VirtualCollectionSchema.model_validate(vc) for vc in virtual_collections],
        request,
    )


@protected_route(router.get, "/virtual/identifiers", [Scope.COLLECTIONS_READ])
def get_virtual_collection_identifiers(
    request: Request,
) -> list[str]:
    """Get virtual collections identifiers endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        list[str]: List of generated virtual collection IDs
    """

    virtual_collections = db_collection_handler.get_virtual_collections(
        type="all",
        only_fields=[VirtualCollection.name, VirtualCollection.type],
        **_virtual_visibility_options(request),
    )

    return [s.id for s in virtual_collections]


@protected_route(router.get, "/smart", [Scope.COLLECTIONS_READ])
def get_smart_collections(
    request: Request,
    updated_after: Annotated[
        datetime | None,
        Query(
            description="Filter smart collections updated after this datetime (ISO 8601 format with timezone information)."
        ),
    ] = None,
) -> list[SmartCollectionSchema]:
    """Get smart collections endpoint

    Args:
        request (Request): Fastapi Request object
        updated_after: Filter smart collections updated after this datetime

    Returns:
        list[SmartCollectionSchema]: List of smart collections
    """

    smart_collections = db_collection_handler.get_smart_collections(
        request.user.id, updated_after=updated_after
    )

    return _hide_collection_roms(
        SmartCollectionSchema.for_user(request.user.id, smart_collections), request
    )


@protected_route(router.get, "/smart/identifiers", [Scope.COLLECTIONS_READ])
def get_smart_collection_identifiers(
    request: Request,
) -> list[int]:
    """Get smart collections identifiers endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        list[int]: List of smart collection IDs
    """

    smart_collections = db_collection_handler.get_smart_collections(
        request.user.id,
        only_fields=[SmartCollection.id],
    )

    return [s.id for s in smart_collections]


@protected_route(router.get, "/{id}", [Scope.COLLECTIONS_READ])
def get_collection(request: Request, id: int) -> CollectionSchema:
    """Get collections endpoint

    Args:
        request (Request): Fastapi Request object
        id (int, optional): Collection id. Defaults to None.

    Returns:
        CollectionSchema: Collection
    """

    collection = db_collection_handler.get_collection(id)
    if not collection:
        raise CollectionNotFoundInDatabaseException(id)

    if collection.user_id != request.user.id and not collection.is_public:
        raise CollectionPermissionError(id)

    return _hide_collection_roms(
        [CollectionSchema.model_validate(collection)], request
    )[0]


@protected_route(router.get, "/virtual/{id}", [Scope.COLLECTIONS_READ])
def get_virtual_collection(request: Request, id: str) -> VirtualCollectionSchema:
    """Get virtual collections endpoint

    Args:
        request (Request): Fastapi Request object
        id (str): Virtual collection id

    Returns:
        VirtualCollectionSchema: Virtual collection
    """

    virtual_collection = db_collection_handler.get_virtual_collection(
        id, **_virtual_visibility_options(request)
    )
    if not virtual_collection:
        raise CollectionNotFoundInDatabaseException(id)

    return _hide_collection_roms(
        [VirtualCollectionSchema.model_validate(virtual_collection)], request
    )[0]


@protected_route(router.get, "/smart/{id}", [Scope.COLLECTIONS_READ])
def get_smart_collection(request: Request, id: int) -> SmartCollectionSchema:
    """Get smart collection endpoint

    Args:
        request (Request): Fastapi Request object
        id (int): Smart collection id

    Returns:
        SmartCollectionSchema: Smart collection
    """

    smart_collection = db_collection_handler.get_smart_collection(id)
    if not smart_collection:
        raise CollectionNotFoundInDatabaseException(id)

    if smart_collection.user_id != request.user.id and not smart_collection.is_public:
        raise CollectionPermissionError(id)

    return _hide_collection_roms(
        [SmartCollectionSchema.model_validate(smart_collection)], request
    )[0]


_manage = import_module("endpoints.collections_manage")
update_collection = _manage.update_collection
CollectionRomsPayload = _manage.CollectionRomsPayload
add_roms_to_collection = _manage.add_roms_to_collection
remove_roms_from_collection = _manage.remove_roms_from_collection
update_smart_collection = _manage.update_smart_collection
delete_collection = _manage.delete_collection
delete_smart_collection = _manage.delete_smart_collection
