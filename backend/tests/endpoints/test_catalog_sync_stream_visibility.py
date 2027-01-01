"""Direct checks for visibility-sensitive sync and streaming projections."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from endpoints import streaming_visibility, sync
from endpoints.sockets import sync as sync_events
from endpoints.sync_payloads import SyncNegotiatePayload


@pytest.mark.parametrize("unrestricted", [True, False])
def test_sync_event_projection(monkeypatch, unrestricted):
    emit = AsyncMock()
    monkeypatch.setattr(
        sync_events, "_get_socket_manager", lambda: SimpleNamespace(emit=emit)
    )
    monkeypatch.setattr(
        sync_events, "public_catalog_is_unrestricted", lambda: unrestricted
    )

    async def send():
        await sync_events.emit_sync_progress(7, "device", 9, 1, 2, "private.sav")
        await sync_events.emit_sync_error(7, "device", 9, "private error")
        await sync_events.emit_sync_conflict(
            7, "device", 9, "private.sav", 12, "conflict"
        )

    asyncio.run(send())
    assert emit.call_count == (3 if unrestricted else 2)
    progress, error = emit.await_args_list[:2]
    assert progress.args[1]["current_file"] == ("private.sav" if unrestricted else None)
    assert error.args[1]["error"] == ("private error" if unrestricted else None)
    assert progress.kwargs["room"] == error.kwargs["room"] == "user:7"
    if unrestricted:
        assert emit.await_args_list[2].args[1]["rom_id"] == 12


def test_sync_session_projection_does_not_mutate_source(monkeypatch):
    now = datetime.now(timezone.utc)
    source = SimpleNamespace(
        id=9,
        device_id="device",
        user_id=7,
        status="FAILED",
        initiated_at=now,
        completed_at=now,
        operations_planned=2,
        operations_completed=1,
        operations_failed=1,
        error_message="private path",
        created_at=now,
        updated_at=now,
    )
    monkeypatch.setattr(sync, "public_catalog_is_unrestricted", lambda: False)
    assert sync._session_response(source).error_message is None
    assert source.error_message == "private path"
    monkeypatch.setattr(sync, "public_catalog_is_unrestricted", lambda: True)
    assert sync._session_response(source).error_message == "private path"


def test_streaming_cached_name_obeys_current_visibility(monkeypatch):
    request = object()
    session = {"rom_id": 12, "rom_name": "Private game"}
    monkeypatch.setattr(
        streaming_visibility, "public_catalog_is_unrestricted", lambda: True
    )
    assert streaming_visibility._session_name(session, request) == "Private game"
    monkeypatch.setattr(
        streaming_visibility, "public_catalog_is_unrestricted", lambda: False
    )
    monkeypatch.setattr(
        streaming_visibility.db_rom_handler, "get_rom", lambda _: object()
    )
    monkeypatch.setattr(streaming_visibility, "assert_rom_visible", lambda *_: None)
    assert streaming_visibility._session_name(session, request) == "Private game"

    def denied(*_):
        raise HTTPException(status_code=404)

    monkeypatch.setattr(streaming_visibility, "assert_rom_visible", denied)
    assert streaming_visibility._session_name(session, request) is None
    assert (
        streaming_visibility._session_name({"rom_id": True, "rom_name": "x"}, request)
        is None
    )
    monkeypatch.setattr(streaming_visibility.db_rom_handler, "get_rom", lambda _: None)
    assert streaming_visibility._session_name(session, request) is None
    assert session["rom_name"] == "Private game"


def test_negotiate_filters_hidden_and_retained_saves(monkeypatch):
    now = datetime.now(timezone.utc)
    request = SimpleNamespace(user=SimpleNamespace(id=7), state=SimpleNamespace())
    device = SimpleNamespace(id="device", sync_enabled=True)
    saves = [
        SimpleNamespace(
            id=i,
            rom_id=rom,
            slot="auto",
            updated_at=now,
            file_name=f"{i}.sav",
            emulator=None,
            content_hash=None,
        )
        for i, rom in [(1, 11), (2, 12), (3, None)]
    ]
    monkeypatch.setattr(sync.db_device_handler, "get_device", lambda **_: device)
    monkeypatch.setattr(sync.db_device_handler, "update_last_seen", lambda **_: None)
    monkeypatch.setattr(
        sync.db_sync_session_handler, "cancel_active_sessions", lambda **_: 0
    )
    monkeypatch.setattr(
        sync.db_sync_session_handler,
        "create_session",
        lambda **_: SimpleNamespace(id=9),
    )
    monkeypatch.setattr(
        sync.db_sync_session_handler, "update_session", lambda **_: None
    )
    monkeypatch.setattr(sync.db_save_handler, "get_saves", lambda **_: saves)
    monkeypatch.setattr(
        sync.db_device_save_sync_handler,
        "get_syncs_for_device_and_saves",
        lambda **_: [],
    )
    monkeypatch.setattr(sync, "is_public_catalog_rom", lambda rom_id: rom_id != 12)
    payload = SyncNegotiatePayload.model_validate(
        {
            "device_id": "device",
            "saves": [
                {
                    "rom_id": 12,
                    "file_name": "hidden.sav",
                    "updated_at": now.isoformat(),
                    "file_size_bytes": 1,
                },
                {
                    "rom_id": 13,
                    "file_name": "new.sav",
                    "updated_at": now.isoformat(),
                    "file_size_bytes": 1,
                },
            ],
        }
    )
    result = sync.negotiate_sync.__wrapped__(request, payload)
    assert {(op.action, op.rom_id) for op in result.operations} == {
        ("download", 11),
        ("upload", 13),
    }
    assert (result.total_download, result.total_upload) == (1, 1)
