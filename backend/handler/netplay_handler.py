import json
from typing import Optional, TypedDict

from handler.database import catalog_visibility
from handler.redis_handler import async_cache


def room_catalog_visible(game_id: str) -> bool:
    """Apply the dormant catalog policy to parseable room identifiers.

    Room identifiers originate from clients and do not establish ROM identity.
    Unparseable legacy identifiers retain their current behavior; a trusted
    binding is required before catalog suppression can be enabled.
    """
    if catalog_visibility.public_catalog_is_unrestricted():
        return True
    try:
        rom_id = int(game_id)
    except (TypeError, ValueError):
        return True
    return rom_id <= 0 or catalog_visibility.is_public_catalog_rom(rom_id)


class NetplayPlayerInfo(TypedDict):
    socketId: str
    player_name: str
    userid: str | None
    playerId: str | None


class NetplayRoom(TypedDict):
    owner: str
    players: dict[str, NetplayPlayerInfo]
    peers: list[str]
    room_name: str
    game_id: str
    domain: Optional[str]
    password: Optional[str]
    max_players: int


class NetplayHandler:
    """A class to handle netplay rooms in Redis."""

    def __init__(self):
        self.hash_name = "netplay:rooms"

    async def get(self, room_id: str) -> NetplayRoom | None:
        """Get a room from Redis."""
        room = await async_cache.hget(self.hash_name, room_id)
        return json.loads(room) if room else None

    async def set(self, room_id: str, room_data: NetplayRoom):
        """Set a room in Redis."""
        return await async_cache.hset(self.hash_name, room_id, json.dumps(room_data))

    async def delete(self, room_ids: list[str]):
        """Delete a room from Redis."""
        return await async_cache.hdel(self.hash_name, *room_ids)

    async def get_all(self) -> dict[str, NetplayRoom]:
        """Get all rooms from Redis."""
        rooms = await async_cache.hgetall(self.hash_name)
        return {room_id: json.loads(room_data) for room_id, room_data in rooms.items()}


netplay_handler = NetplayHandler()
