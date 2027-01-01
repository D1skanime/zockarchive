from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import HTTPException, status

from exceptions.storage_exceptions import StoragePolicyDenied
from handler.filesystem.gallery_upload_rollback import GalleryCommitIndeterminateError
from handler.filesystem.owned_asset_update import locked_owned_asset_update
from handler.filesystem.storage_policy import (
    StorageDescriptor,
    StorageGrant,
    StorageOperation,
    StoragePolicy,
)


@asynccontextmanager
async def locked_owned_api_asset_update(*args, **kwargs):
    """Expose an uncertain commit without pretending that a retry is safe."""
    try:
        async with locked_owned_asset_update(*args, **kwargs) as result:
            yield result
    except GalleryCommitIndeterminateError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Save or state update outcome is unknown; reload before retrying",
        ) from exc


def authorize_api_storage_operation(
    operation: StorageOperation,
    storage: StorageDescriptor,
    *,
    caller_text: str | None = None,
) -> StorageGrant:
    """Translate one trusted storage policy decision for direct API callers."""
    del caller_text
    try:
        return StoragePolicy.authorize(operation, storage)
    except StoragePolicyDenied as denial:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": denial.code,
                "operation": denial.operation,
                "storage_class": denial.storage_class,
                "storage_id": denial.storage_id,
            },
        ) from denial
