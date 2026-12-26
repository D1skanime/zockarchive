"""Concurrent primary metadata-provider lookups for one ROM scan."""

from __future__ import annotations

from typing import Any

from handler.metadata import (
    meta_flashpoint_handler,
    meta_gamelist_handler,
    meta_hltb_handler,
    meta_igdb_handler,
    meta_libretro_handler,
    meta_moby_handler,
)
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.flashpoint_handler import FLASHPOINT_PLATFORM_LIST, FlashpointRom
from handler.metadata.gamelist_handler import GamelistRom
from handler.metadata.hasheous_handler import HasheousRom
from handler.metadata.hltb_handler import HLTB_PLATFORM_LIST, HLTBRom
from handler.metadata.igdb_contracts import IGDBRom
from handler.metadata.igdb_handler import IGDB_PLATFORM_LIST
from handler.metadata.learning import ScanDecision, ScanDecisionLevel
from handler.metadata.libretro_handler import LIBRETRO_PLATFORM_LIST, LibretroRom
from handler.metadata.moby_handler import MOBYGAMES_PLATFORM_LIST, MobyGamesRom
from handler.metadata.playmatch_handler import PlaymatchRomMatch
from handler.scan_metadata_application import learned_provider_result_is_valid
from handler.scan_metadata_discovery import (
    _is_steam_only_windows_igdb_recovery,
    _windows_igdb_lookup_name,
    get_main_platform_igdb_id,
)
from handler.scan_types import MetadataSource, ScanType
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from utils import emoji
from utils.scan_provider_observation import mark_provider_invoked

LOGGER_MODULE_NAME = {"module_name": "scan"}


def _learned_exact_id(
    decision: ScanDecision | None, provider: str, current_id: object
) -> int | None:
    """Return a usable learned ID without replacing a current assignment."""
    if decision is None:
        return None
    target = decision.exact_target_for(provider)
    if (
        decision.level is not ScanDecisionLevel.EXACT
        or target is None
        or current_id is not None
    ):
        return None
    try:
        return int(target.provider_id)
    except (TypeError, ValueError):
        return None


def _is_community_exact_target(decision: ScanDecision | None, provider: str) -> bool:
    """Keep a failed Community target out of name-based fallback discovery."""
    return bool(
        decision is not None
        and decision.origin == "community"
        and decision.level is ScanDecisionLevel.EXACT
        and decision.exact_target_for(provider) is not None
    )


def _learned_suggestion_title(
    decision: ScanDecision | None, provider: str
) -> str | None:
    """Return only a supported transformed title, never an inferred identity."""
    if decision is None:
        return None
    variants = decision.variants_for(provider)
    return next((item.title for item in variants if item.index > 0), None)


def _allow_learned_query_variants(
    scan_type: ScanType,
    newly_added: bool,
    decision: ScanDecision | None,
) -> bool:
    """Allow bounded variants only for open discovery, never existing metadata."""
    return scan_type is ScanType.UNMATCHED or (
        scan_type is ScanType.QUICK
        and newly_added
        and decision is not None
        and decision.level is ScanDecisionLevel.OPEN
    )


def _learned_query_titles(
    decision: ScanDecision | None,
    provider: str,
    fallback: str,
    *,
    allow_variants: bool,
) -> tuple[str, ...]:
    """Keep provider requests finite outside eligible open discovery scans."""
    if not allow_variants or decision is None:
        return (fallback,)
    titles = tuple(item.title for item in decision.variants_for(provider))
    return titles or (fallback,)


async def primary_provider_fetches(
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
    learning_decision = getattr(context, "learning_decision", None)
    from handler.scan_metadata_result import record_scan_decision_attribution

    record_scan_decision_attribution(rom, learning_decision)

    async def fetch_igdb_rom(
        playmatch_rom: PlaymatchRomMatch, hasheous_rom: HasheousRom
    ) -> IGDBRom:
        if (
            MetadataSource.IGDB in metadata_sources
            and platform.igdb_id
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or (scan_type == ScanType.UPDATE and rom.igdb_id)
                or _is_steam_only_windows_igdb_recovery(
                    platform.slug,
                    rom.steam_id,
                    rom.igdb_id,
                    scan_type,
                    metadata_sources,
                )
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.igdb_id or not rom.igdb_metadata)
                    and rom.platform_slug in IGDB_PLATFORM_LIST
                )
            )
        ):
            mark_provider_invoked(meta_igdb_handler.is_enabled())
            learned_id = _learned_exact_id(learning_decision, "igdb", rom.igdb_id)
            if learned_id is not None:
                learned_rom = await meta_igdb_handler.get_rom_by_id(rom, learned_id)
                if learned_provider_result_is_valid(
                    learning_decision,
                    platform_id=platform.id,
                    provider="igdb",
                    identifier_field="igdb_id",
                    result=learned_rom,
                ):
                    return learned_rom
                return IGDBRom(igdb_id=None)
            # Use Hasheous match to get the IGDB ID
            h_igdb_id = hasheous_rom.get("igdb_id")
            if h_igdb_id:
                log.debug(
                    f"{hl(rom_attrs['fs_name'])} identified by Hasheous as "
                    f"{hl(str(h_igdb_id), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
                    extra=LOGGER_MODULE_NAME,
                )
                return await meta_igdb_handler.get_rom_by_id(rom, h_igdb_id)

            # Use Playmatch matches to get the IGDB ID
            if playmatch_rom["igdb_id"] is not None:
                log.debug(
                    f"{hl(rom_attrs['fs_name'])} identified by Playmatch as "
                    f"{hl(str(playmatch_rom['igdb_id']), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
                    extra=LOGGER_MODULE_NAME,
                )

                return await meta_igdb_handler.get_rom_by_id(
                    rom, playmatch_rom["igdb_id"]
                )

            main_platform_igdb_id = get_main_platform_igdb_id(platform)
            if scan_type == ScanType.UPDATE and rom.igdb_id:
                # Use the ID to refetch the metadata from IGDB
                return await meta_igdb_handler.get_rom_by_id(rom, rom.igdb_id)
            else:
                # If no matches found, use the file name to get the IGDB ID
                for lookup_name in _learned_query_titles(
                    learning_decision,
                    "igdb",
                    rom_attrs["fs_name"],
                    allow_variants=_allow_learned_query_variants(
                        scan_type, newly_added, learning_decision
                    ),
                ):
                    if platform.slug == UPS.WIN:
                        lookup_name = _windows_igdb_lookup_name(lookup_name)
                    result = await meta_igdb_handler.get_rom(
                        rom, lookup_name, main_platform_igdb_id or platform.igdb_id
                    )
                    if result.get("igdb_id"):
                        return result
                return IGDBRom(igdb_id=None)

        return IGDBRom(igdb_id=None)

    async def fetch_gamelist_rom() -> GamelistRom:
        if MetadataSource.GAMELIST in metadata_sources and (
            newly_added
            or scan_type == ScanType.COMPLETE
            or (scan_type == ScanType.UPDATE and rom.gamelist_id)
            or (
                scan_type == ScanType.UNMATCHED
                and (not rom.gamelist_id or not rom.gamelist_metadata)
            )
        ):
            mark_provider_invoked(meta_gamelist_handler.is_enabled())
            return await meta_gamelist_handler.get_rom(
                rom_attrs["fs_name"], platform, rom
            )

        return GamelistRom(gamelist_id=None)

    async def fetch_flashpoint_rom() -> FlashpointRom:
        if (
            MetadataSource.FLASHPOINT in metadata_sources
            and platform.slug in FLASHPOINT_PLATFORM_LIST
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or (scan_type == ScanType.UPDATE and rom.flashpoint_id)
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.flashpoint_id or not rom.flashpoint_metadata)
                    and platform.slug in FLASHPOINT_PLATFORM_LIST
                )
            )
        ):
            mark_provider_invoked(meta_flashpoint_handler.is_enabled())
            if (scan_type == ScanType.UPDATE and rom.flashpoint_id) or (
                scan_type == ScanType.UNMATCHED
                and rom.flashpoint_id
                and not rom.flashpoint_metadata
            ):
                return await meta_flashpoint_handler.get_rom_by_id(rom.flashpoint_id)
            else:
                return await meta_flashpoint_handler.get_rom(
                    rom_attrs["fs_name"], platform.slug
                )

        return FlashpointRom(flashpoint_id=None)

    async def fetch_libretro_rom() -> LibretroRom:
        if (
            MetadataSource.LIBRETRO in metadata_sources
            and platform.slug in LIBRETRO_PLATFORM_LIST
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or (scan_type == ScanType.UPDATE and rom.libretro_id)
                or (scan_type == ScanType.UNMATCHED and not rom.libretro_id)
            )
        ):
            mark_provider_invoked(meta_libretro_handler.is_enabled())
            return await meta_libretro_handler.get_rom(
                rom_attrs["fs_name"], platform.slug
            )

        return LibretroRom(libretro_id=None)

    async def fetch_hltb_rom() -> HLTBRom:
        if (
            MetadataSource.HLTB in metadata_sources
            and platform.slug in HLTB_PLATFORM_LIST
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or (scan_type == ScanType.UPDATE and rom.hltb_id)
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.hltb_id or not rom.hltb_metadata)
                )
            )
        ):
            mark_provider_invoked(meta_hltb_handler.is_enabled())
            return await meta_hltb_handler.get_rom(rom_attrs["fs_name"], platform.slug)

        return HLTBRom(hltb_id=None)

    async def fetch_moby_rom(playmatch_rom: PlaymatchRomMatch) -> MobyGamesRom:
        if (
            MetadataSource.MOBY in metadata_sources
            and platform.moby_id
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or (scan_type == ScanType.UPDATE and rom.moby_id)
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.moby_id or not rom.moby_metadata)
                    and rom.platform_slug in MOBYGAMES_PLATFORM_LIST
                )
            )
        ):
            mark_provider_invoked(meta_moby_handler.is_enabled())
            learned_id = _learned_exact_id(learning_decision, "moby", rom.moby_id)
            if learned_id is not None:
                learned_rom = await meta_moby_handler.get_rom_by_id(learned_id)
                if learned_provider_result_is_valid(
                    learning_decision,
                    platform_id=platform.id,
                    provider="moby",
                    identifier_field="moby_id",
                    result=learned_rom,
                ):
                    return learned_rom
                return MobyGamesRom(moby_id=None)
            if scan_type == ScanType.UPDATE and rom.moby_id:
                return await meta_moby_handler.get_rom_by_id(rom.moby_id)

            if playmatch_rom["moby_id"] is not None:
                log.debug(
                    f"{hl(rom_attrs['fs_name'])} identified by Playmatch as MobyGames "
                    f"{hl(str(playmatch_rom['moby_id']), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
                    extra=LOGGER_MODULE_NAME,
                )
                return await meta_moby_handler.get_rom_by_id(playmatch_rom["moby_id"])

            for lookup_name in _learned_query_titles(
                learning_decision,
                "moby",
                rom_attrs["fs_name"],
                allow_variants=_allow_learned_query_variants(
                    scan_type, newly_added, learning_decision
                ),
            ):
                result = await meta_moby_handler.get_rom(
                    lookup_name, platform_moby_id=platform.moby_id
                )
                if result.get("moby_id"):
                    return result
            return MobyGamesRom(moby_id=None)

        return MobyGamesRom(moby_id=None)

    return (
        (fetch_igdb_rom(playmatch_rom, hasheous_rom), IGDBRom(igdb_id=None)),
        (fetch_moby_rom(playmatch_rom), MobyGamesRom(moby_id=None)),
        (fetch_flashpoint_rom(), FlashpointRom(flashpoint_id=None)),
        (fetch_hltb_rom(), HLTBRom(hltb_id=None)),
        (fetch_gamelist_rom(), GamelistRom(gamelist_id=None)),
        (fetch_libretro_rom(), LibretroRom(libretro_id=None)),
    )
