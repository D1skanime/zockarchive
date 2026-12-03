"""Direct contracts for PS3 exact ScreenScraper orchestration."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from handler.metadata import meta_ss_handler
from handler.metadata.ps3_title_id import PS3TitleIdEvidence
from handler.metadata.ss_handler import SSRom
from handler.scan_metadata_secondary_providers import secondary_provider_fetches
from handler.scan_types import MetadataSource, ScanType


def _context(*, serial: str | None, conflict: bool = False):
    return SimpleNamespace(
        metadata_sources={MetadataSource.SS},
        platform=SimpleNamespace(ss_id=109, slug="ps3", hasheous_id=None),
        rom=SimpleNamespace(
            ss_id=None,
            platform_slug="ps3",
            ra_id=None,
            ra_metadata=None,
            launchbox_id=None,
            launchbox_metadata=None,
            hasheous_id=None,
            hasheous_metadata=None,
            steam_id=None,
        ),
        rom_attrs={"fs_name": "Uncharted"},
        scan_type=ScanType.COMPLETE,
        newly_added=False,
        get_match_files=Mock(return_value=[]),
        metadata_locale=None,
        launchbox_remote_enabled=False,
        ps3_title_id=PS3TitleIdEvidence(serial=serial, conflict=conflict),
        fs_rom={"fs_name": "Uncharted"},
    )


async def _fetch_ss(context):
    tasks = await secondary_provider_fetches(context, {"ss_id": None}, {}, None)
    results = await asyncio.gather(*(task for task, _fallback in tasks))
    return results[0]


def test_confirmed_ps3_title_id_returns_before_hash_or_fuzzy_lookup(monkeypatch):
    exact = AsyncMock(return_value=SSRom(ss_id=42, name="Regional edition"))
    lookup = AsyncMock(return_value=(SSRom(ss_id=None), False))
    monkeypatch.setattr(meta_ss_handler, "is_enabled", lambda: True)
    monkeypatch.setattr(meta_ss_handler, "get_rom", exact)
    monkeypatch.setattr(meta_ss_handler, "lookup_rom", lookup)

    result = asyncio.run(_fetch_ss(_context(serial="BCES01693")))

    assert result["ss_id"] == 42
    lookup.assert_not_awaited()
    assert exact.await_args_list[0].kwargs["ps3_serial_only"] is True


def test_missing_ps3_title_id_result_continues_once_to_existing_fallback(monkeypatch):
    get_rom = AsyncMock(side_effect=[SSRom(ss_id=None), SSRom(ss_id=7)])
    lookup = AsyncMock(return_value=(SSRom(ss_id=None), False))
    monkeypatch.setattr(meta_ss_handler, "is_enabled", lambda: True)
    monkeypatch.setattr(meta_ss_handler, "get_rom", get_rom)
    monkeypatch.setattr(meta_ss_handler, "lookup_rom", lookup)

    result = asyncio.run(_fetch_ss(_context(serial="BCES01693")))

    assert result["ss_id"] == 7
    lookup.assert_awaited_once()
    assert get_rom.await_count == 2
    fallback_call = get_rom.await_args_list[1]
    assert fallback_call.kwargs["ps3_title_id_conflict"] is True


def test_conflicting_ps3_evidence_keeps_existing_non_exact_path(monkeypatch):
    get_rom = AsyncMock(return_value=SSRom(ss_id=7))
    lookup = AsyncMock(return_value=(SSRom(ss_id=None), False))
    monkeypatch.setattr(meta_ss_handler, "is_enabled", lambda: True)
    monkeypatch.setattr(meta_ss_handler, "get_rom", get_rom)
    monkeypatch.setattr(meta_ss_handler, "lookup_rom", lookup)

    result = asyncio.run(_fetch_ss(_context(serial="BCES01693", conflict=True)))

    assert result["ss_id"] == 7
    lookup.assert_awaited_once()
    fallback_call = get_rom.await_args
    assert fallback_call is not None
    assert fallback_call.kwargs.get("ps3_serial_only") is not True
    assert fallback_call.kwargs["ps3_title_id_conflict"] is True
