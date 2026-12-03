from __future__ import annotations

from contextlib import closing
from io import BytesIO
from types import SimpleNamespace
from typing import cast
from zipfile import ZipFile

import pytest
from fastapi import HTTPException, status
from fastapi.responses import StreamingResponse

from handler.download_manifest_delivery import manifest_attachment_response
from handler.filesystem.storage_access import DownloadCapability
from handler.storage.read_context import MappingReadContext
from models.download_manifest import DownloadManifest
from utils.zip_cache import AuthorizedZipSource, ZipFileEntry


class _BoundaryContext:
    def __init__(self) -> None:
        self.calls = 0

    def boundary(self) -> None:
        self.calls += 1


class _Access:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.close_calls = 0

    def binary_file(self):
        return closing(BytesIO(self.data))

    def close(self) -> None:
        self.close_calls += 1


class _Preflight:
    def __init__(self, sources: list[AuthorizedZipSource]) -> None:
        self.sources = sources
        self.calls = 0

    def preflight_manifest_members(self, _manifest: DownloadManifest):
        self.calls += 1
        return self.sources


def _source(destination: str, data: bytes):
    context = _BoundaryContext()
    access = _Access(data)
    return (
        AuthorizedZipSource(
            entry=ZipFileEntry(destination, 1, 1, destination, len(data), 1.0),
            context=cast(MappingReadContext, context),
            access=cast(DownloadCapability, access),
        ),
        context,
        access,
    )


async def _body(response: StreamingResponse) -> bytes:
    return b"".join([chunk async for chunk in response.body_iterator])


@pytest.mark.asyncio
async def test_manifest_attachment_streams_authorized_zip_paths_and_closes_sources() -> (
    None
):
    first, first_context, first_access = _source("PS3_GAME/USRDIR/EBOOT.BIN", b"boot")
    second, second_context, second_access = _source("PS3_DISC.SFB", b"disc")
    preflight = _Preflight([first, second])
    manifest = cast(
        DownloadManifest,
        SimpleNamespace(rom=SimpleNamespace(fs_name="folder-game"), archive_etag=None),
    )

    response = await manifest_attachment_response(
        manifest,
        preflight,
        lambda error: HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR),
    )

    assert isinstance(response, StreamingResponse)
    assert response.media_type == "application/zip"
    assert response.headers["content-disposition"].startswith(
        'attachment; filename="folder-game.zip"'
    )
    assert response.headers["accept-ranges"] == "none"
    assert response.headers["x-accel-buffering"] == "no"
    assert "content-length" not in response.headers

    with ZipFile(BytesIO(await _body(response))) as archive:
        assert archive.read("PS3_GAME/USRDIR/EBOOT.BIN") == b"boot"
        assert archive.read("PS3_DISC.SFB") == b"disc"

    assert preflight.calls == 1
    assert (first_context.calls, second_context.calls) == (2, 2)
    assert (first_access.close_calls, second_access.close_calls) == (1, 1)


@pytest.mark.asyncio
async def test_manifest_attachment_rejects_ranges_before_source_preflight() -> None:
    preflight = _Preflight([])
    manifest = cast(
        DownloadManifest,
        SimpleNamespace(rom=SimpleNamespace(fs_name="folder-game"), archive_etag=None),
    )

    with pytest.raises(HTTPException) as raised:
        await manifest_attachment_response(
            manifest,
            preflight,
            lambda error: HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR),
            range_header="bytes=0-99",
        )

    assert raised.value.status_code == status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE
    assert raised.value.detail == {"code": "streamed_archive_range_unsupported"}
    assert preflight.calls == 0
