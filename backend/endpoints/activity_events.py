"""Publish activity removal without exposing non-public ROM identities."""

from endpoints.responses.activity import ActivityClearSchema
from handler.activity_handler import activity_rom_visible
from handler.socket_handler import socket_handler


async def emit_activity_clear(user_id: int, device_id: str, rom_id: int) -> None:
    if activity_rom_visible(rom_id):
        await socket_handler.socket_server.emit(
            "activity:clear",
            ActivityClearSchema(
                user_id=user_id, device_id=device_id, rom_id=rom_id
            ).model_dump(),
        )
    else:
        # Clients reload their own authorized projection without an identity leak.
        await socket_handler.socket_server.emit("activity:invalidate")
