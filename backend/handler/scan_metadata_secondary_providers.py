"""Concurrent secondary metadata-provider lookups for one ROM scan."""

from __future__ import annotations

import asyncio
from typing import Any

from adapters.services.screenscraper import ScreenScraperRateLimitError
from handler.metadata import (
    meta_hasheous_handler,
    meta_launchbox_handler,
    meta_ra_handler,
    meta_ss_handler,
    meta_steam_handler,
)
from handler.metadata.hasheous_handler import HASHEOUS_PLATFORM_LIST, HasheousRom
from handler.metadata.launchbox_handler.media import populate_rom_specific_paths
from handler.metadata.launchbox_handler.platforms import LAUNCHBOX_PLATFORM_LIST
from handler.metadata.launchbox_handler.types import LaunchboxRom
from handler.metadata.pc_steam_enrichment import (
    SteamPcEnrichmentRequest,
    resolve_steam_pc_enrichment,
)
from handler.metadata.playmatch_handler import PlaymatchRomMatch
from handler.metadata.ra_handler import RA_PLATFORM_LIST, RAGameRom
from handler.metadata.ss_handler import (
    SCREENSAVER_PLATFORM_LIST,
    SSRom,
    note_rate_limited_rom,
)
from handler.metadata.steam_handler import STEAM_PLATFORMS
from handler.scan_metadata_application import learned_provider_result_is_valid
from handler.scan_metadata_discovery import _steam_scan_current
from handler.scan_metadata_primary_providers import (
    _allow_learned_query_variants,
    _is_community_exact_target,
    _learned_exact_id,
    _learned_query_titles,
)
from handler.scan_types import MetadataSource, ScanType
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from utils import emoji
from utils.scan_provider_observation import mark_provider_invoked

LOGGER_MODULE_NAME = {"module_name": "scan"}


async def secondary_provider_fetches(
    context: Any,
    playmatch_rom: Any,
    hasheous_rom: Any,
    _runtime: Any,
) -> tuple[tuple[Any, Any], ...]:
    metadata_sources = context.metadata_sources
    platform = context.platform
    rom = context.rom
    rom_attrs = context.rom_attrs
    scan_type = context.scan_type
    newly_added = context.newly_added
    get_match_files = context.get_match_files
    metadata_locale = context.metadata_locale
    launchbox_remote_enabled = context.launchbox_remote_enabled
    ps3_title_id = context.ps3_title_id
    fs_rom = context.fs_rom
    learning_decision = getattr(context, "learning_decision", None)

    async def fetch_ss_rom(playmatch_rom: PlaymatchRomMatch) -> SSRom:
        if (
            MetadataSource.SS in metadata_sources
            and platform.ss_id
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or (scan_type == ScanType.UPDATE and rom.ss_id)
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.ss_id or not rom.ss_metadata)
                    and rom.platform_slug in SCREENSAVER_PLATFORM_LIST
                )
            )
        ):
            # One refusal means the per-minute budget is already spent, so give
            # up on this ROM rather than spending another retried request (and
            # its backoff) on the fallback lookups.
            mark_provider_invoked(meta_ss_handler.is_enabled())
            try:
                learned_id = _learned_exact_id(learning_decision, "ss", rom.ss_id)
                if learned_id is not None:
                    learned_rom = await meta_ss_handler.get_rom_by_id(
                        rom, learned_id, metadata_locale=metadata_locale
                    )
                    if learned_provider_result_is_valid(
                        learning_decision,
                        platform_id=platform.id,
                        provider="ss",
                        identifier_field="ss_id",
                        result=learned_rom,
                    ):
                        return learned_rom
                    return SSRom(ss_id=None)
                # Use the ID to refetch metadata
                if scan_type == ScanType.UPDATE and rom.ss_id:
                    return await meta_ss_handler.get_rom_by_id(
                        rom, rom.ss_id, metadata_locale=metadata_locale
                    )

                # Use Playmatch's hash-based id when available
                if playmatch_rom["ss_id"] is not None:
                    log.debug(
                        f"{hl(rom_attrs['fs_name'])} identified by Playmatch as ScreenScraper "
                        f"{hl(str(playmatch_rom['ss_id']), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
                        extra=LOGGER_MODULE_NAME,
                    )
                    return await meta_ss_handler.get_rom_by_id(
                        rom, playmatch_rom["ss_id"], metadata_locale=metadata_locale
                    )

                # A validated PARAM.SFO/directory Title-ID identifies a PS3
                # release more precisely than either a file hash or a filename.
                # Probe it first; a miss intentionally continues through the
                # established hash and fuzzy fallback below.
                tried_ps3_serial = bool(
                    platform.ss_id and ps3_title_id.serial and not ps3_title_id.conflict
                )
                if tried_ps3_serial:
                    exact_ps3_rom = await meta_ss_handler.get_rom(
                        rom,
                        rom_attrs["fs_name"],
                        platform_ss_id=platform.ss_id,
                        metadata_locale=metadata_locale,
                        ps3_title_id=ps3_title_id.serial,
                        ps3_serial_only=True,
                    )
                    if exact_ps3_rom.get("ss_id"):
                        return exact_ps3_rom

                # Use the file hashes for lookup
                game_by_hash, is_not_game = await meta_ss_handler.lookup_rom(
                    rom,
                    platform.ss_id,
                    get_match_files(),
                    metadata_locale=metadata_locale,
                )
                if game_by_hash.get("ss_id") or is_not_game:
                    return game_by_hash

                # Fallback to the filename
                for lookup_name in _learned_query_titles(
                    learning_decision,
                    "ss",
                    rom_attrs["fs_name"],
                    allow_variants=_allow_learned_query_variants(
                        scan_type, newly_added, learning_decision
                    ),
                ):
                    result = await meta_ss_handler.get_rom(
                        rom,
                        lookup_name,
                        platform_ss_id=platform.ss_id,
                        metadata_locale=metadata_locale,
                        ps3_title_id=ps3_title_id.serial,
                        # The exact request above already consumed trusted serial
                        # evidence. Do not repeat it after a hash miss.
                        ps3_title_id_conflict=ps3_title_id.conflict or tried_ps3_serial,
                    )
                    if result.get("ss_id"):
                        return result
                return SSRom(ss_id=None)
            except ScreenScraperRateLimitError:
                from handler.scan_metadata_result import record_auxiliary_warning

                record_auxiliary_warning(
                    "ss", fs_rom["fs_name"], "metadata_rate_limited"
                )
                note_rate_limited_rom(rom_attrs["fs_name"])
                return SSRom(ss_id=None)

        return SSRom(ss_id=None)

    async def fetch_launchbox_rom(
        platform_slug: str, playmatch_rom: PlaymatchRomMatch
    ) -> LaunchboxRom:
        if MetadataSource.LAUNCHBOX in metadata_sources and (
            newly_added
            or scan_type == ScanType.COMPLETE
            or (scan_type == ScanType.UPDATE and rom.launchbox_id)
            or (
                scan_type == ScanType.UNMATCHED
                and (not rom.launchbox_id or not rom.launchbox_metadata)
                and rom.platform_slug in LAUNCHBOX_PLATFORM_LIST
            )
        ):
            mark_provider_invoked(meta_launchbox_handler.is_enabled())
            learned_id = _learned_exact_id(
                learning_decision, "launchbox", rom.launchbox_id
            )
            if learned_id is not None:
                learned_rom = await meta_launchbox_handler.get_rom_by_id(
                    learned_id,
                    remote_enabled=launchbox_remote_enabled,
                    fs_name=rom_attrs["fs_name"],
                    platform_slug=platform_slug,
                )
                if learned_provider_result_is_valid(
                    learning_decision,
                    platform_id=platform.id,
                    provider="launchbox",
                    identifier_field="launchbox_id",
                    result=learned_rom,
                ):
                    return learned_rom
                if _is_community_exact_target(learning_decision, "launchbox"):
                    return LaunchboxRom(launchbox_id=None)
                # Local LaunchBox XML has no by-ID path. A learned remote-ID
                # miss must therefore retain the ordinary name lookup, which
                # can still resolve the same game from the local source.
            if (
                scan_type == ScanType.UPDATE
                and rom.launchbox_id
                and launchbox_remote_enabled
            ):
                launchbox_rom = await meta_launchbox_handler.get_rom_by_id(
                    rom.launchbox_id,
                    remote_enabled=True,
                    fs_name=rom_attrs["fs_name"],
                    platform_slug=platform_slug,
                )
            elif (
                scan_type == ScanType.UNMATCHED
                and rom.launchbox_id
                and not rom.launchbox_metadata
                and launchbox_remote_enabled
            ):
                # ID was set manually but metadata was never fetched
                launchbox_rom = await meta_launchbox_handler.get_rom_by_id(
                    rom.launchbox_id,
                    remote_enabled=True,
                    fs_name=rom_attrs["fs_name"],
                    platform_slug=platform_slug,
                )
            elif playmatch_rom["launchbox_id"] is not None and launchbox_remote_enabled:
                log.debug(
                    f"{hl(rom_attrs['fs_name'])} identified by Playmatch as LaunchBox "
                    f"{hl(str(playmatch_rom['launchbox_id']), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
                    extra=LOGGER_MODULE_NAME,
                )
                launchbox_rom = await meta_launchbox_handler.get_rom_by_id(
                    playmatch_rom["launchbox_id"],
                    remote_enabled=True,
                    fs_name=rom_attrs["fs_name"],
                    platform_slug=platform_slug,
                )
            else:
                launchbox_rom = LaunchboxRom(launchbox_id=None)
                for lookup_name in _learned_query_titles(
                    learning_decision,
                    "launchbox",
                    rom_attrs["fs_name"],
                    allow_variants=_allow_learned_query_variants(
                        scan_type, newly_added, learning_decision
                    ),
                ):
                    launchbox_rom = await meta_launchbox_handler.get_rom(
                        lookup_name,
                        platform_slug,
                        remote_enabled=launchbox_remote_enabled,
                    )
                    if launchbox_rom.get("launchbox_id"):
                        break

            metadata = launchbox_rom.get("launchbox_metadata")
            if metadata:
                populate_rom_specific_paths(metadata, rom)

            return launchbox_rom

        return LaunchboxRom(launchbox_id=None)

    async def fetch_ra_rom(hasheous_rom: HasheousRom) -> RAGameRom:
        if (
            MetadataSource.RA in metadata_sources
            and platform.ra_id
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or scan_type == ScanType.HASHES
                or (scan_type == ScanType.UPDATE and rom.ra_id)
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.ra_id or not rom.ra_metadata)
                    and rom.platform_slug in RA_PLATFORM_LIST
                )
            )
        ):
            # Use Hasheous match to get the RA ID
            mark_provider_invoked(meta_ra_handler.is_enabled())
            h_ra_id = hasheous_rom.get("ra_id")
            if h_ra_id:
                log.debug(
                    f"{hl(rom_attrs['fs_name'])} identified by Hasheous as "
                    f"{hl(str(h_ra_id), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
                    extra=LOGGER_MODULE_NAME,
                )
                return await meta_ra_handler.get_rom_by_id(rom=rom, ra_id=h_ra_id)

            if (scan_type == ScanType.UPDATE and rom.ra_id) or (
                scan_type == ScanType.UNMATCHED and rom.ra_id and not rom.ra_metadata
            ):
                return await meta_ra_handler.get_rom_by_id(rom=rom, ra_id=rom.ra_id)
            else:
                return await meta_ra_handler.get_rom(
                    rom=rom, ra_hash=rom_attrs["ra_hash"]
                )

        return RAGameRom(ra_id=None)

    async def fetch_hasheous_rom(hasheous_rom: HasheousRom) -> HasheousRom:
        if (
            MetadataSource.HASHEOUS in metadata_sources
            and platform.hasheous_id
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or scan_type == ScanType.HASHES
                or (scan_type == ScanType.UPDATE and rom.hasheous_id)
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.hasheous_id or not rom.hasheous_metadata)
                    and rom.platform_slug in HASHEOUS_PLATFORM_LIST
                )
            )
        ):
            mark_provider_invoked(meta_hasheous_handler.is_enabled())
            (
                igdb_game,
                ra_game,
            ) = await asyncio.gather(
                meta_hasheous_handler.get_igdb_game(hasheous_rom),
                meta_hasheous_handler.get_ra_game(hasheous_rom),
            )

            return HasheousRom(
                {
                    **hasheous_rom,
                    **ra_game,
                    **igdb_game,
                }
            )

        return HasheousRom(hasheous_id=None, igdb_id=None, tgdb_id=None, ra_id=None)

    async def fetch_steam_updates() -> dict[str, Any]:
        # D-03: Steam parity covers new-platform, UPDATE, and COMPLETE scans
        # for the supported PC platforms only. QUICK/HASHES remain unchanged.
        if (
            platform.slug not in STEAM_PLATFORMS
            or MetadataSource.STEAM not in metadata_sources
            or not (
                (newly_added and scan_type is ScanType.NEW_PLATFORMS)
                or scan_type is ScanType.COMPLETE
                or (
                    scan_type is ScanType.UPDATE
                    and isinstance(rom.steam_id, int)
                    and not isinstance(rom.steam_id, bool)
                    and rom.steam_id > 0
                )
            )
        ):
            return {}
        mark_provider_invoked(meta_steam_handler.is_enabled())
        return await resolve_steam_pc_enrichment(
            SteamPcEnrichmentRequest(
                scan_context=scan_type.value,
                current=_steam_scan_current(rom),
                platform_slug=platform.slug,
                fs_name=rom_attrs["fs_name"],
                metadata_sources=metadata_sources,
                metadata_locale=metadata_locale,
            )
        )

    return (
        (fetch_ss_rom(playmatch_rom), SSRom(ss_id=None)),
        (fetch_ra_rom(hasheous_rom), RAGameRom(ra_id=None)),
        (
            fetch_launchbox_rom(platform.slug, playmatch_rom),
            LaunchboxRom(launchbox_id=None),
        ),
        (
            fetch_hasheous_rom(hasheous_rom),
            HasheousRom(hasheous_id=None, igdb_id=None, tgdb_id=None, ra_id=None),
        ),
        (fetch_steam_updates(), {}),
    )
