"""Owned-file conflict responses for the accepted catalog foundation."""

import asyncio
from contextlib import asynccontextmanager

import pytest
from fastapi import HTTPException

from endpoints import storage_policy
from exceptions.storage_exceptions import OwnedWriterBusyError
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.filesystem.gallery_upload_rollback import GalleryCommitIndeterminateError


@pytest.mark.parametrize(
    "wrapper_name,dependency_name",
    [
        ("locked_owned_api_asset_update", "locked_owned_asset_update"),
        ("locked_owned_api_rom_upload", "locked_owned_rom_upload"),
    ],
)
@pytest.mark.parametrize(
    "error,expected",
    [
        (OwnedWriterBusyError(), 503),
        (CatalogFenceUnavailable("owner changed"), 409),
        (GalleryCommitIndeterminateError("unknown outcome"), 503),
    ],
)
def test_owned_file_conflicts_become_retryable_or_reload_responses(
    monkeypatch, wrapper_name, dependency_name, error, expected
):
    @asynccontextmanager
    async def failing(*args, **kwargs):
        raise error
        yield

    monkeypatch.setattr(storage_policy, dependency_name, failing)

    async def invoke():
        async with getattr(storage_policy, wrapper_name)():
            pytest.fail("failed operation must not reach the write body")

    with pytest.raises(HTTPException) as captured:
        asyncio.run(invoke())
    assert captured.value.status_code == expected
    detail = captured.value.detail.lower()
    assert "retry" in detail or "reload" in detail
