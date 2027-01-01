import json
from io import BytesIO
from typing import Annotated

from fastapi import Form, HTTPException
from fastapi import Path as PathVar
from fastapi import Request, UploadFile, status
from pydantic import BaseModel as PydanticBaseModel

from decorators.auth import protected_route
from endpoints.collection_router import router
from endpoints.collections import COLLECTION_ARTWORK_FILE
from endpoints.responses.collection import (
    CollectionSchema,
    SmartCollectionSchema,
)
from endpoints.roms import refresh_affected_smart_collections
from endpoints.storage_policy import authorize_api_storage_operation
from exceptions.endpoint_exceptions import (
    CollectionNotFoundInDatabaseException,
    CollectionPermissionError,
)
from handler.auth.constants import Scope
from handler.database import db_collection_handler
from handler.filesystem import fs_resource_handler, storage_composition
from handler.filesystem.assets_handler import validate_image_upload
from handler.filesystem.base_handler import CoverSize
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from utils.validation import ValidationError


@protected_route(router.put, "/{id}", [Scope.COLLECTIONS_WRITE])
async def update_collection(
    request: Request,
    id: int,
    remove_cover: bool = False,
    is_public: bool | None = None,
    artwork: UploadFile | None = COLLECTION_ARTWORK_FILE,
    rom_ids: str = Form(
        ...,
        description="Collection ROM IDs as a JSON array string (e.g. [1,2,3]).",
    ),
    name: str | None = Form(default=None),
    description: str | None = Form(default=None),
    url_cover: str | None = Form(default=None, description="Updated remote cover URL."),
) -> CollectionSchema:
    authorize_api_storage_operation(
        StorageOperation.COVER_WRITE,
        storage_composition.owned[OwnedStorageKind.RESOURCES],
    )

    """Update collection endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        CollectionSchema: Updated collection
    """
    collection = db_collection_handler.get_collection(id)
    if not collection:
        raise CollectionNotFoundInDatabaseException(id)

    if collection.user_id != request.user.id:
        raise CollectionPermissionError(id)

    if not collection:
        raise CollectionNotFoundInDatabaseException(id)

    try:
        parsed_rom_ids = json.loads(rom_ids)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=422,
            detail="Invalid list for rom_ids field in update collection",
        ) from e

    cleaned_data = {
        "name": name if name is not None else collection.name,
        "description": (
            description if description is not None else collection.description
        ),
        "is_public": is_public if is_public is not None else collection.is_public,
        "user_id": request.user.id,
    }

    if remove_cover:
        cleaned_data.update(await fs_resource_handler.remove_cover(collection))
        cleaned_data.update({"url_cover": ""})
    else:
        if artwork is not None and artwork.filename is not None:
            file_ext = validate_image_upload(artwork, label="Artwork")
            artwork_content = BytesIO(await artwork.read())
            (
                path_cover_l,
                path_cover_s,
            ) = await fs_resource_handler.store_artwork(
                collection, artwork_content, file_ext
            )

            cleaned_data.update(
                {
                    "url_cover": "",
                    "path_cover_s": path_cover_s,
                    "path_cover_l": path_cover_l,
                }
            )
        else:
            current_url_cover = (
                url_cover if url_cover is not None else collection.url_cover
            )
            if (
                current_url_cover != collection.url_cover
                or not fs_resource_handler.cover_exists(collection, CoverSize.BIG)
            ):
                try:
                    path_cover_s, path_cover_l = await fs_resource_handler.get_cover(
                        entity=collection,
                        overwrite=True,
                        url_cover=current_url_cover,
                    )
                    cleaned_data.update(
                        {
                            "url_cover": current_url_cover,
                            "path_cover_s": path_cover_s,
                            "path_cover_l": path_cover_l,
                        }
                    )
                except ValidationError as e:
                    log.error(f"Invalid cover URL in update_collection: {str(e)}")
                    raise HTTPException(status_code=400, detail=str(e)) from e

    updated_collection = db_collection_handler.update_collection(
        id, cleaned_data, parsed_rom_ids
    )

    return CollectionSchema.model_validate(updated_collection)


class CollectionRomsPayload(PydanticBaseModel):
    rom_ids: list[int]


@protected_route(router.post, "/{id}/roms", [Scope.COLLECTIONS_WRITE])
async def add_roms_to_collection(
    request: Request,
    id: int,
    payload: CollectionRomsPayload,
) -> CollectionSchema:
    """Atomically add ROMs to a collection without replacing the full list.

    Args:
        request (Request): Fastapi Request object
        id (int): Collection id
        payload (CollectionRomsPayload): ROM IDs to add

    Returns:
        CollectionSchema: Updated collection
    """
    collection = db_collection_handler.get_collection(id)
    if not collection:
        raise CollectionNotFoundInDatabaseException(id)

    if collection.user_id != request.user.id:
        raise CollectionPermissionError(id)

    updated_collection = db_collection_handler.add_roms_to_collection(
        id, payload.rom_ids
    )
    refresh_affected_smart_collections(payload.rom_ids, membership_only=True)
    return CollectionSchema.model_validate(updated_collection)


@protected_route(router.delete, "/{id}/roms", [Scope.COLLECTIONS_WRITE])
async def remove_roms_from_collection(
    request: Request,
    id: int,
    payload: CollectionRomsPayload,
) -> CollectionSchema:
    """Atomically remove ROMs from a collection without replacing the full list.

    Args:
        request (Request): Fastapi Request object
        id (int): Collection id
        payload (CollectionRomsPayload): ROM IDs to remove

    Returns:
        CollectionSchema: Updated collection
    """
    collection = db_collection_handler.get_collection(id)
    if not collection:
        raise CollectionNotFoundInDatabaseException(id)

    if collection.user_id != request.user.id:
        raise CollectionPermissionError(id)

    updated_collection = db_collection_handler.remove_roms_from_collection(
        id, payload.rom_ids
    )
    refresh_affected_smart_collections(payload.rom_ids, membership_only=True)
    return CollectionSchema.model_validate(updated_collection)


@protected_route(router.put, "/smart/{id}", [Scope.COLLECTIONS_WRITE])
async def update_smart_collection(
    request: Request,
    id: int,
    is_public: bool | None = None,
    name: str | None = Form(default=None),
    description: str | None = Form(default=None),
    filter_criteria: str | None = Form(
        default=None,
        description="Updated smart collection filters as a JSON string.",
    ),
) -> SmartCollectionSchema:
    """Update smart collection endpoint

    Args:
        request (Request): Fastapi Request object
        id (int): Smart collection id

    Returns:
        SmartCollectionSchema: Updated smart collection
    """
    smart_collection = db_collection_handler.get_smart_collection(id)
    if not smart_collection:
        raise CollectionNotFoundInDatabaseException(id)

    if smart_collection.user_id != request.user.id:
        raise CollectionPermissionError(id)

    # Parse filter criteria if provided
    parsed_filter_criteria = smart_collection.filter_criteria
    if filter_criteria is not None:
        try:
            parsed_filter_criteria = json.loads(filter_criteria)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid JSON for filter_criteria field",
            ) from e

    cleaned_data = {
        "name": name if name is not None else smart_collection.name,
        "description": (
            description if description is not None else smart_collection.description
        ),
        "filter_criteria": parsed_filter_criteria,
        "is_public": is_public if is_public is not None else smart_collection.is_public,
        "user_id": request.user.id,
    }

    updated_smart_collection = db_collection_handler.update_smart_collection(
        id, cleaned_data
    )

    smart_collection = (
        db_collection_handler.refresh_smart_collection(id) or updated_smart_collection
    )

    return SmartCollectionSchema.model_validate(smart_collection)


@protected_route(
    router.delete,
    "/{id}",
    [Scope.COLLECTIONS_WRITE],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def delete_collection(
    request: Request,
    id: Annotated[int, PathVar(description="Collection internal id.", ge=1)],
) -> None:
    authorize_api_storage_operation(
        StorageOperation.DELETE, storage_composition.owned[OwnedStorageKind.RESOURCES]
    )

    """Delete a collection by ID."""
    collection = db_collection_handler.get_collection(id)
    if not collection:
        raise CollectionNotFoundInDatabaseException(id)

    if collection.user_id != request.user.id:
        raise CollectionPermissionError(id)

    log.info(f"Deleting {hl(collection.name, color=BLUE)} from database")
    db_collection_handler.delete_collection(id)

    try:
        await fs_resource_handler.remove_directory(collection.fs_resources_path)
    except FileNotFoundError:
        log.error(
            f"Couldn't find resources to delete for {hl(collection.name, color=BLUE)}"
        )


@protected_route(
    router.delete,
    "/smart/{id}",
    [Scope.COLLECTIONS_WRITE],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def delete_smart_collection(
    request: Request,
    id: Annotated[int, PathVar(description="Smart collection internal id.", ge=1)],
) -> None:
    """Delete a smart collection by ID."""
    smart_collection = db_collection_handler.get_smart_collection(id)
    if not smart_collection:
        raise CollectionNotFoundInDatabaseException(id)

    if smart_collection.user_id != request.user.id:
        raise CollectionPermissionError(id)

    log.info(f"Deleting {hl(smart_collection.name, color=BLUE)} from database")
    db_collection_handler.delete_smart_collection(id)
