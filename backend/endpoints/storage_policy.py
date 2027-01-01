from __future__ import annotations

from contextlib import asynccontextmanager, contextmanager

from fastapi import HTTPException, status

from exceptions.storage_exceptions import OwnedWriterBusyError, StoragePolicyDenied
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.filesystem.gallery_upload_rollback import GalleryCommitIndeterminateError
from handler.filesystem.owned_asset_update import (
    locked_owned_asset_update,
    locked_owned_rom_upload,
)
from handler.filesystem.owned_writer_domain import owned_writer_domain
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
    except CatalogFenceUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The save, state or ROM changed; reload before retrying",
        ) from exc
    except OwnedWriterBusyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Another owned file operation is in progress; retry shortly",
        ) from exc


@asynccontextmanager
async def locked_owned_api_rom_upload(*args, **kwargs):
    """Report an indeterminate upload commit to API clients."""
    try:
        async with locked_owned_rom_upload(*args, **kwargs) as result:
            yield result
    except GalleryCommitIndeterminateError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Save or state upload outcome is unknown; reload before retrying",
        ) from exc
    except CatalogFenceUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The ROM changed; reload before retrying",
        ) from exc
    except OwnedWriterBusyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Another owned file operation is in progress; retry shortly",
        ) from exc


@contextmanager
def api_owned_writer_domain():
    try:
        with owned_writer_domain():
            yield
    except OwnedWriterBusyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Another owned file operation is in progress; retry shortly",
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
