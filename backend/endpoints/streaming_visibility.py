"""Project cached session names through current catalog visibility."""

from typing import Any

from fastapi import HTTPException, Request

from handler.auth.dependencies import assert_rom_visible
from handler.database import db_rom_handler
from handler.database.catalog_visibility import public_catalog_is_unrestricted


def _session_name(session: dict[str, Any], request: Request) -> str | None:
    """Expose cached names only while their current ROM remains visible."""
    if public_catalog_is_unrestricted():
        return session.get("rom_name")
    rom_id = session.get("rom_id")
    if not isinstance(rom_id, int) or isinstance(rom_id, bool):
        return None
    rom = db_rom_handler.get_rom(rom_id)
    if rom is None:
        return None
    from exceptions.endpoint_exceptions import RomNotFoundInDatabaseException

    try:
        assert_rom_visible(request, rom)
    except (HTTPException, RomNotFoundInDatabaseException):
        return None
    return session.get("rom_name")
