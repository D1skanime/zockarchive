"""Accepted QUICK-scan contracts for learned provider query variants."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from handler.metadata import (
    meta_igdb_handler,
    meta_launchbox_handler,
    meta_moby_handler,
    meta_ss_handler,
)
from handler.metadata.igdb_contracts import IGDBRom
from handler.metadata.launchbox_handler.types import LaunchboxRom
from handler.metadata.learning.scan_decision import ScanDecisionLevel
from handler.metadata.moby_handler import MobyGamesRom
from handler.metadata.ps3_title_id import PS3TitleIdEvidence
from handler.metadata.ss_handler import SSRom
from handler.scan_metadata_primary_providers import primary_provider_fetches
from handler.scan_metadata_secondary_providers import secondary_provider_fetches
from handler.scan_types import MetadataSource, ScanType

ORIGINAL = "Adventures of Lolo (Europe)-d1sk"
LEARNED = "adventures of lolo"


class _OpenQuickDecision:
    level = ScanDecisionLevel.OPEN
    exact_targets = ()
    origin = "ordinary"
    reason_code = "open"

    @staticmethod
    def exact_target_for(_provider):
        return None

    @staticmethod
    def variants_for(_provider):
        return (
            SimpleNamespace(title=ORIGINAL),
            SimpleNamespace(title=LEARNED),
        )


def _context(source: MetadataSource):
    return SimpleNamespace(
        metadata_sources={source},
        platform=SimpleNamespace(
            slug="gb", fs_slug="gb", igdb_id=33, moby_id=42, ss_id=9
        ),
        rom=SimpleNamespace(
            platform_slug="gb",
            igdb_id=None,
            igdb_metadata=None,
            moby_id=None,
            moby_metadata=None,
            ss_id=None,
            ss_metadata=None,
            launchbox_id=None,
            launchbox_metadata=None,
            ra_id=None,
            ra_metadata=None,
            hasheous_id=None,
            hasheous_metadata=None,
            steam_id=None,
        ),
        rom_attrs={"fs_name": ORIGINAL},
        scan_type=ScanType.QUICK,
        newly_added=True,
        learning_decision=_OpenQuickDecision(),
        get_match_files=lambda: [],
        metadata_locale=None,
        launchbox_remote_enabled=False,
        ps3_title_id=PS3TitleIdEvidence(serial=None, conflict=False),
        fs_rom={"fs_name": ORIGINAL},
    )


async def _primary_result(context, playmatch):
    tasks = await primary_provider_fetches(context, playmatch, {}, None)
    return await asyncio.gather(*(task for task, _fallback in tasks))


async def _secondary_result(context, playmatch):
    tasks = await secondary_provider_fetches(context, playmatch, {}, None)
    return await asyncio.gather(*(task for task, _fallback in tasks))


def test_quick_open_igdb_and_moby_paths_try_the_learned_variant(monkeypatch):
    igdb_lookup = AsyncMock(side_effect=[IGDBRom(igdb_id=None), IGDBRom(igdb_id=7)])
    moby_lookup = AsyncMock(
        side_effect=[MobyGamesRom(moby_id=None), MobyGamesRom(moby_id=8)]
    )
    monkeypatch.setattr(meta_igdb_handler, "is_enabled", lambda: True)
    monkeypatch.setattr(meta_moby_handler, "is_enabled", lambda: True)
    monkeypatch.setattr(meta_igdb_handler, "get_rom", igdb_lookup)
    monkeypatch.setattr(meta_moby_handler, "get_rom", moby_lookup)
    monkeypatch.setattr(
        "handler.scan_metadata_primary_providers.get_main_platform_igdb_id",
        lambda _platform: 33,
    )

    igdb_results = asyncio.run(
        _primary_result(_context(MetadataSource.IGDB), {"igdb_id": None})
    )
    moby_results = asyncio.run(
        _primary_result(_context(MetadataSource.MOBY), {"moby_id": None})
    )

    assert igdb_results[0]["igdb_id"] == 7
    assert [call.args[1] for call in igdb_lookup.await_args_list] == [ORIGINAL, LEARNED]
    assert moby_results[1]["moby_id"] == 8
    assert [call.args[0] for call in moby_lookup.await_args_list] == [ORIGINAL, LEARNED]


def test_quick_open_ss_and_launchbox_paths_try_the_learned_variant(monkeypatch):
    ss_lookup = AsyncMock(side_effect=[SSRom(ss_id=None), SSRom(ss_id=9)])
    launchbox_lookup = AsyncMock(
        side_effect=[LaunchboxRom(launchbox_id=None), LaunchboxRom(launchbox_id=10)]
    )
    monkeypatch.setattr(meta_ss_handler, "is_enabled", lambda: True)
    monkeypatch.setattr(meta_launchbox_handler, "is_enabled", lambda: True)
    monkeypatch.setattr(
        meta_ss_handler,
        "lookup_rom",
        AsyncMock(return_value=(SSRom(ss_id=None), False)),
    )
    monkeypatch.setattr(meta_ss_handler, "get_rom", ss_lookup)
    monkeypatch.setattr(meta_launchbox_handler, "get_rom", launchbox_lookup)

    ss_results = asyncio.run(
        _secondary_result(_context(MetadataSource.SS), {"ss_id": None})
    )
    launchbox_results = asyncio.run(
        _secondary_result(_context(MetadataSource.LAUNCHBOX), {"launchbox_id": None})
    )

    assert ss_results[0]["ss_id"] == 9
    assert [call.args[1] for call in ss_lookup.await_args_list] == [ORIGINAL, LEARNED]
    assert launchbox_results[2]["launchbox_id"] == 10
    assert [call.args[0] for call in launchbox_lookup.await_args_list] == [
        ORIGINAL,
        LEARNED,
    ]
