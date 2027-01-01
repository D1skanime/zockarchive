from importlib import import_module
from unittest.mock import AsyncMock

import pytest

# Initialize auth before endpoint imports to avoid the application import cycle.
import_module("handler.auth")
netplay = import_module("endpoints.netplay")
netplay_socket = import_module("endpoints.sockets.netplay")
netplay_module = import_module("handler.netplay_handler")


def room(game_id):
    return {
        "owner": "owner",
        "players": {"1": {"socketId": "owner", "player_name": "Player"}},
        "peers": [],
        "room_name": "Room",
        "game_id": game_id,
        "domain": None,
        "password": None,
        "max_players": 4,
    }


@pytest.mark.parametrize(
    "game_id, expected", [("12", False), ("11", True), ("default", True), ("0", True)]
)
def test_room_filter_preserves_legacy_identifiers(monkeypatch, game_id, expected):
    policy = netplay_module.catalog_visibility
    monkeypatch.setattr(policy, "public_catalog_is_unrestricted", lambda: False)
    monkeypatch.setattr(policy, "is_public_catalog_rom", lambda rom_id: rom_id != 12)
    assert netplay_module.room_catalog_visible(game_id) is expected


@pytest.mark.asyncio
async def test_list_filters_nonpublic_rooms_without_deleting_them(monkeypatch):
    rooms = {"visible": room("11"), "restricted": room("12")}
    monkeypatch.setattr(
        netplay.netplay_handler, "get_all", AsyncMock(return_value=rooms)
    )
    monkeypatch.setattr(
        netplay, "room_catalog_visible", lambda game_id: game_id != "12"
    )
    assert list(await netplay.get_rooms.__wrapped__(None, "11")) == ["visible"]
    assert await netplay.get_rooms.__wrapped__(None, "12") == {}
    assert set(rooms) == {"visible", "restricted"}


@pytest.mark.asyncio
async def test_join_and_open_reject_nonpublic_room_before_mutation(monkeypatch):
    monkeypatch.setattr(
        netplay_socket, "room_catalog_visible", lambda game_id: game_id != "12"
    )
    monkeypatch.setattr(
        netplay_socket.netplay_handler, "get", AsyncMock(return_value=room("12"))
    )
    write = AsyncMock()
    monkeypatch.setattr(netplay_socket.netplay_handler, "set", write)
    data = {"extra": {"sessionid": "room", "userid": "1", "game_id": "12"}}
    assert await netplay_socket.open_room("sid", data) == "Room not found"
    assert await netplay_socket.join_room("sid", data) == "Room not found"
    write.assert_not_awaited()
