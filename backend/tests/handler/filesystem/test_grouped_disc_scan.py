from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

import pytest

from handler.filesystem.rom_scan import ParsedRomFiles
from handler.filesystem.roms_handler import FSRomsHandler
from models.rom import Rom


@pytest.mark.asyncio
async def test_grouped_scan_uses_source_names_without_mutating_the_catalog_rom(
    monkeypatch,
):
    rom = SimpleNamespace(
        fs_name="Resident Evil - Code - Veronica (Germany) (Disc1) (Track1).zip",
        fs_name_no_tags="Resident Evil - Code - Veronica",
        fs_name_no_ext="Resident Evil - Code - Veronica (Germany) (Disc1) (Track1)",
        fs_extension="zip",
    )
    original_parts = (
        rom.fs_name,
        rom.fs_name_no_tags,
        rom.fs_name_no_ext,
        rom.fs_extension,
    )
    scan = AsyncMock(
        return_value=ParsedRomFiles([], "", "", "", ""),
    )
    monkeypatch.setattr("handler.filesystem.roms_handler.get_rom_files", scan)
    handler = object.__new__(FSRomsHandler)
    sources = [rom.fs_name, "Resident Evil - Code - Veronica (Germany) (Disc2).zip"]

    await handler.get_rom_files(cast(Rom, rom), grouped_source_files=sources)

    assert [call.args[1] for call in scan.await_args_list] == [rom, rom]
    assert [call.kwargs["source_name"] for call in scan.await_args_list] == sources
    assert (
        rom.fs_name,
        rom.fs_name_no_tags,
        rom.fs_name_no_ext,
        rom.fs_extension,
    ) == original_parts
