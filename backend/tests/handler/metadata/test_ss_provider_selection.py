"""Direct safeguards for explicit ScreenScraper provider assignments."""

from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import pytest

from handler.metadata.ss_handler import SSHandler
from handler.metadata.ss_metadata_mapping import SSRom
from handler.metadata.ss_provider_selection import (
    accept_matching_ss_rom,
    detach_ss_provider,
    update_ss_provider,
)
from models.rom import Rom


def test_accept_matching_ss_rom_requires_exact_normalized_title() -> None:
    selected = cast(SSRom, {"ss_id": 418344, "name": "Diablo IV", "ss_metadata": {}})

    assert accept_matching_ss_rom(selected, "  diablo iv ") == selected
    wrong_title = cast(SSRom, {"ss_id": 291010, "name": "Diablo II", "ss_metadata": {}})
    assert accept_matching_ss_rom(wrong_title, "Diablo IV") == {
        "ss_id": None,
        "ss_metadata": {},
    }


def test_detach_ss_provider_only_clears_screenscraper_state() -> None:
    rom = cast(
        Rom,
        SimpleNamespace(
            igdb_metadata={
                "provider_media_inventories": {
                    "igdb": {"url_covers": ["https://example.test/cover.webp"]},
                    "ss": {"url_covers": ["https://example.test/wrong.webp"]},
                },
                "provider_media": {"url_covers": ["https://example.test/cover.webp"]},
            }
        ),
    )

    detached = detach_ss_provider(rom)

    assert detached["ss_id"] is None
    assert detached["ss_metadata"] == {}
    assert detached["url_manual"] == ""
    metadata = cast(dict[str, object], detached["igdb_metadata"])
    inventories = cast(
        dict[str, dict[str, list[str]]], metadata["provider_media_inventories"]
    )
    assert set(inventories) == {"igdb"}
    assert inventories["igdb"]["url_covers"] == ["https://example.test/cover.webp"]


@pytest.mark.asyncio
async def test_update_ss_provider_skips_lookup_when_association_is_unchanged() -> None:
    lookup = AsyncMock()
    handler = cast(SSHandler, SimpleNamespace(get_rom_by_id=lookup))
    rom = cast(Rom, SimpleNamespace(ss_id=418344, igdb_metadata={}))

    updated = await update_ss_provider(handler, rom, 418344, "Diablo IV", "de")

    assert updated == {}
    lookup.assert_not_awaited()
