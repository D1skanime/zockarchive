"""ScreenScraper selection safeguards used by the ROM update endpoint."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, cast

from handler.metadata import rom_media
from models.rom import Rom

from .ss_metadata_mapping import SSRom

if TYPE_CHECKING:
    from .ss_handler import SSHandler


def accept_matching_ss_rom(ss_rom: SSRom, requested_name: str) -> SSRom:
    """Keep a fetched ScreenScraper record only when its title is exact.

    Explicit provider assignment must not turn a similarly named sequel into
    the ROM's persistent association.
    """
    candidate_name = str(ss_rom.get("name") or "").casefold().strip()
    if ss_rom.get("ss_id") and candidate_name == requested_name.casefold().strip():
        return ss_rom
    return cast(SSRom, {"ss_id": None, "ss_metadata": {}})


def detach_ss_provider(rom: Rom) -> dict[str, object]:
    """Clear ScreenScraper state without retaining its media or manual source."""
    return {
        "ss_id": None,
        "ss_metadata": {},
        "igdb_metadata": rom_media.without_provider_media_inventory(
            rom.igdb_metadata, "ss"
        ),
        "url_manual": "",
    }


async def update_ss_provider(
    handler: SSHandler,
    rom: Rom,
    ss_id: int | None,
    requested_name: str,
    metadata_locale: str | None,
) -> Mapping[str, object]:
    """Fetch a changed selection or detach the provider's retained sources."""
    if ss_id and ss_id != rom.ss_id:
        ss_rom = await handler.get_rom_by_id(
            rom, ss_id, metadata_locale=metadata_locale
        )
        return accept_matching_ss_rom(ss_rom, requested_name)
    if rom.ss_id and not ss_id:
        return detach_ss_provider(rom)
    return {}
