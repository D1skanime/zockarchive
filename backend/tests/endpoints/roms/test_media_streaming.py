"""Direct contracts for bounded, authorized parent-media delivery."""

import os
from collections.abc import Awaitable, Callable
from types import SimpleNamespace
from typing import cast

import pytest
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from endpoints.roms import media as media_endpoint
from handler.filesystem.storage_access import OwnedRead
from handler.filesystem.storage_policy import OwnedStorageKind


class _OwnedAccess:
    def __init__(self, path: str) -> None:
        self._descriptor = os.open(path, os.O_RDONLY)
        self.close_calls = 0

    def fileno(self) -> int:
        return self._descriptor

    def close(self) -> None:
        self.close_calls += 1
        if self.close_calls == 1:
            os.close(self._descriptor)


async def _body(response: StreamingResponse) -> bytes:
    return b"".join([chunk async for chunk in response.body_iterator])


async def _content_handler(request: object, rom_id: int, media_id: int):
    """Invoke the route body after the separately-owned auth decorator."""
    handler = cast(
        Callable[[object, int, int], Awaitable[StreamingResponse]],
        media_endpoint.get_media_content.__wrapped__,
    )
    return await handler(request, rom_id, media_id)


@pytest.mark.asyncio
async def test_owned_media_content_streams_authorized_bytes_in_bounded_chunks(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    payload = b"media" * ((media_endpoint._MEDIA_STREAM_CHUNK_SIZE * 2 // 5) + 1)
    artifact = tmp_path / "hero.webp"
    artifact.write_bytes(payload)
    access = _OwnedAccess(str(artifact))
    media = SimpleNamespace(
        id=7, owned_path="roms/42/media/hero.webp", mime_type="image/webp"
    )

    monkeypatch.setattr(media_endpoint, "_visible_rom", lambda request, rom_id: None)
    monkeypatch.setattr(
        media_endpoint.db_rom_handler,
        "get_owned_media_catalog",
        lambda rom_id: [media],
    )
    monkeypatch.setattr(
        media_endpoint,
        "storage_composition",
        SimpleNamespace(owned={OwnedStorageKind.RESOURCES: object()}),
    )
    monkeypatch.setattr(
        media_endpoint,
        "open_owned_access",
        lambda storage, operation, path: cast(OwnedRead, access),
    )

    response = await _content_handler(SimpleNamespace(), 42, 7)

    assert isinstance(response, StreamingResponse)
    assert response.media_type == "image/webp"
    assert response.headers["content-length"] == str(len(payload))
    assert response.headers["content-disposition"] == 'inline; filename="hero.webp"'
    assert response.headers["x-content-type-options"] == "nosniff"
    assert await _body(response) == payload
    assert access.close_calls == 1


@pytest.mark.asyncio
async def test_owned_media_content_rejects_unknown_media_before_opening_storage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    opened = False

    def open_access(*_args):
        nonlocal opened
        opened = True
        raise AssertionError("storage must not be opened for an unknown media id")

    monkeypatch.setattr(media_endpoint, "_visible_rom", lambda request, rom_id: None)
    monkeypatch.setattr(
        media_endpoint.db_rom_handler,
        "get_owned_media_catalog",
        lambda rom_id: [],
    )
    monkeypatch.setattr(media_endpoint, "open_owned_access", open_access)

    with pytest.raises(HTTPException) as raised:
        await _content_handler(SimpleNamespace(), 42, 999)

    assert raised.value.status_code == 404
    assert opened is False
