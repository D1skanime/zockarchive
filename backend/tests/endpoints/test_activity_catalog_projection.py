from importlib import import_module
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

# Initialize auth before endpoint imports to avoid the application import cycle.
import_module("handler.auth")
activity = import_module("endpoints.activity")
activity_events = import_module("endpoints.activity_events")
socket_activity = import_module("endpoints.sockets.activity")


def entry(rom_id, device_id="device"):
    return dict(
        user_id=1,
        username="user",
        avatar_path="",
        rom_id=rom_id,
        rom_name=f"game {rom_id}",
        rom_cover_path="",
        screenshot_path="",
        platform_slug="",
        platform_name="",
        device_id=device_id,
        device_type="web",
        started_at="2026-01-01T00:00:00Z",
    )


def test_projection_rechecks_catalog_and_user_permissions(monkeypatch):
    monkeypatch.setattr(activity, "activity_rom_visible", lambda rom_id: rom_id != 12)
    monkeypatch.setattr(
        activity,
        "get_permissions",
        lambda _: SimpleNamespace(
            is_admin=False, hidden_platform_ids={5}, hidden_rom_ids=set()
        ),
    )
    hidden = []

    def get_hidden(ids, platforms, roms):
        hidden.append((ids, platforms, roms))
        return [11]

    monkeypatch.setattr(activity.db_rom_handler, "get_hidden_rom_ids_among", get_hidden)
    assert activity._visible_activity(None, [entry(11), entry(12), entry(13)]) == [
        activity.ActivityEntrySchema(**entry(13))
    ]
    assert hidden == [([11, 13], [5], [])]


@pytest.mark.asyncio
@pytest.mark.parametrize("visible", [True, False])
async def test_clear_publisher_hides_nonpublic_identity(monkeypatch, visible):
    emit = AsyncMock()
    monkeypatch.setattr(activity_events, "activity_rom_visible", lambda _: visible)
    monkeypatch.setattr(activity_events.socket_handler.socket_server, "emit", emit)
    await activity_events.emit_activity_clear(1, "device", 12)
    if visible:
        emit.assert_awaited_once_with(
            "activity:clear", {"user_id": 1, "device_id": "device", "rom_id": 12}
        )
    else:
        emit.assert_awaited_once_with("activity:invalidate")


@pytest.mark.asyncio
async def test_heartbeat_missing_rom_returns_404_before_writes(monkeypatch):
    monkeypatch.setattr(activity.db_rom_handler, "get_rom", lambda _: None)
    write = AsyncMock()
    monkeypatch.setattr(activity.activity_handler, "set_active", write)
    with pytest.raises(HTTPException) as error:
        await activity.device_heartbeat.__wrapped__(
            SimpleNamespace(),
            activity.DeviceHeartbeatPayload(rom_id=12, device_id="device"),
        )
    assert error.value.status_code == 404
    write.assert_not_awaited()


@pytest.mark.asyncio
async def test_socket_uses_authenticated_identity_and_filters_broadcast(monkeypatch):
    monkeypatch.setattr(
        socket_activity, "_authenticated_user_id", AsyncMock(return_value=1)
    )
    build = AsyncMock(return_value=entry(12))
    monkeypatch.setattr(socket_activity, "_build_entry", build)
    monkeypatch.setattr(socket_activity.activity_handler, "set_active", AsyncMock())
    monkeypatch.setattr(socket_activity, "_store_session", AsyncMock())
    monkeypatch.setattr(socket_activity, "activity_rom_visible", lambda _: False)
    emit = AsyncMock()
    monkeypatch.setattr(socket_activity.socket_handler.socket_server, "emit", emit)
    await socket_activity.activity_heartbeat(
        "sid", {"user_id": 999, "device_id": "device", "rom_id": 12}
    )
    build.assert_awaited_once_with(
        user_id=1, device_id="device", rom_id=12, preserve_started_at=True
    )
    emit.assert_not_awaited()


@pytest.mark.asyncio
async def test_socket_stop_uses_stored_device_and_publisher(monkeypatch):
    monkeypatch.setattr(
        socket_activity, "_authenticated_user_id", AsyncMock(return_value=1)
    )
    monkeypatch.setattr(
        socket_activity,
        "_session",
        AsyncMock(return_value={"activity_device_id": "device"}),
    )
    monkeypatch.setattr(
        socket_activity.activity_handler, "clear_active", AsyncMock(return_value=12)
    )
    publish = AsyncMock()
    monkeypatch.setattr(socket_activity, "emit_activity_clear", publish)
    await socket_activity.activity_stop("sid")
    publish.assert_awaited_once_with(1, "device", 12)
