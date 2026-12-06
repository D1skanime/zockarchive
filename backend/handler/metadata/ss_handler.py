"""ScreenScraper lookup facade.

The public provider path remains here while media mapping, platform data and
per-scan bookkeeping live in focused modules.
"""

from __future__ import annotations

import re
from typing import cast

from fastapi import HTTPException
from unidecode import unidecode as uc

from adapters.services.screenscraper import ScreenScraperService
from adapters.services.screenscraper_types import SSGame
from config import SCREENSCRAPER_PASSWORD, SCREENSCRAPER_USER
from logger.logger import log
from models.rom import Rom, RomFile

from .base_handler import (
    PS2_OPL_REGEX,
    SONY_SERIAL_REGEX,
    SWITCH_PRODUCT_ID_REGEX,
    SWITCH_TITLEDB_REGEX,
    MetadataHandler,
)
from .base_handler import UniversalPlatformSlug as UPS
from .sony_serials import extract_ps3_serial, prepare_ps3_serial_title_term
from .ss_descriptions import valid_ss_id
from .ss_matching import SSMatchingMixin
from .ss_media import (  # noqa: F401
    SSMetadata,
    SSMetadataMedia,
    SSRom,
    _get_rom_type,
    build_ss_game,
)
from .ss_platforms import (
    ARCADES_SS_IDS,
    PS1_SS_ID,
    PS2_SS_ID,
    PS3_SS_ID,
    PSP_SS_ID,
    SCREENSAVER_PLATFORM_LIST,
    SWITCH_SS_ID,
    SSPlatform,
)
from .ss_scan_state import (  # noqa: F401
    ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG,
    SS_TAG_REGEX,
    _is_daily_quota_error,
    _is_notgame,
    add_ss_auth_to_url,
    begin_scan,
    get_preferred_languages,
    get_preferred_media_types,
    get_preferred_regions,
    get_rate_limited_rom_names,
    get_taxonomy_languages,
    log_quota,
    log_scan_summary,
    note_rate_limited_rom,
    reset_rate_limited_roms,
)


class SSHandler(SSMatchingMixin, MetadataHandler):
    def __init__(self) -> None:
        self.ss_service = ScreenScraperService()

    @classmethod
    def is_enabled(cls) -> bool:
        return bool(SCREENSCRAPER_USER and SCREENSCRAPER_PASSWORD)

    async def heartbeat(self) -> bool:
        if not self.is_enabled():
            return False

        try:
            response = await self.ss_service.get_infra_info()
        except Exception as e:
            log.error("Error checking ScreenScraper API: %s", e)
            return False

        return bool(response.get("response", {}))

    @staticmethod
    def extract_ss_id_from_filename(fs_name: str) -> int | None:
        """Extract ScreenScraper ID from filename tag like (ss-12345)."""
        match = SS_TAG_REGEX.search(fs_name)
        if match:
            return int(match.group(1))
        return None

    async def _search_rom(
        self, search_term: str, platform_ss_id: int, split_game_name: bool = False
    ) -> SSGame | None:
        if not platform_ss_id:
            return None

        roms = await self.ss_service.search_games(
            term=uc(search_term),
            system_id=platform_ss_id,
        )

        games_by_name: dict[str, SSGame] = {}
        for rom in roms:
            if _is_notgame(rom):
                log.warning(
                    "ScreenScraper: Received notgame entry in search results, ignoring"
                )
                continue
            for name in rom.get("noms", []):
                if name["text"] not in games_by_name or int(rom["id"]) < int(
                    games_by_name[name["text"]]["id"]
                ):
                    games_by_name[name["text"]] = rom

        best_match, best_score = self.find_best_match(
            search_term,
            list(games_by_name.keys()),
            split_game_name=split_game_name,
        )
        if best_match:
            log.debug(
                f"Found match for '{search_term}' -> '{best_match}' (score: {best_score:.3f})"
            )
            return games_by_name[best_match]

        return None

    def get_platform(self, slug: str) -> SSPlatform:
        if slug not in SCREENSAVER_PLATFORM_LIST:
            return SSPlatform(ss_id=None, slug=slug)

        platform = SCREENSAVER_PLATFORM_LIST[UPS(slug)]

        return SSPlatform(
            ss_id=platform["id"],
            slug=slug,
            name=platform["name"],
        )

    async def lookup_rom(
        self,
        rom: Rom,
        platform_ss_id: int,
        files: list[RomFile],
        *,
        metadata_locale: str | None = None,
        descriptions_only: bool = False,
    ) -> tuple[SSRom, bool]:
        if descriptions_only:
            result = (
                await self.get_rom_by_id(
                    rom,
                    rom.ss_id,
                    metadata_locale=metadata_locale,
                    descriptions_only=True,
                )
                if rom.ss_id
                else cast(SSRom, {})
            )
            return result, False

        if not self.is_enabled():
            return SSRom(ss_id=None), False

        if not platform_ss_id:
            return SSRom(ss_id=None), False

        filtered_files = [
            file
            for file in files
            if file.file_size_bytes > 0
            and file.is_top_level
            and (
                UPS(rom.platform_slug)
                not in ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG
                or file.file_extension
                in ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG[UPS(rom.platform_slug)]
            )
        ]

        # Select the largest file by size, as it is most likely to be the main ROM file.
        # This increases the accuracy of metadata lookups, since the largest file is
        # expected to have the correct and complete hash values for external services.
        first_file = max(filtered_files, key=lambda f: f.file_size_bytes, default=None)
        if first_file is None:
            return SSRom(ss_id=None), False

        md5_hash = first_file.md5_hash
        sha1_hash = first_file.sha1_hash
        crc_hash = first_file.crc_hash
        fs_size_bytes = first_file.file_size_bytes
        rom_name = (
            first_file.archive_members[0]["name"].split("/")[-1]
            if first_file.archive_members is not None
            and len(first_file.archive_members) == 1
            else first_file.file_name
        )

        # Files on NON_HASHABLE_PLATFORMS (or any file when SKIP_HASH_CALCULATION
        # is enabled) have no hashes. jeuInfos can still identify the game from the
        # filename (romnom) + platform (systemeid) — a stronger matcher than the
        # jeuRecherche name search the get_rom fallback uses — so only bail out when
        # we have neither a hash nor a filename to match on.
        if not (md5_hash or sha1_hash or crc_hash or rom_name):
            log.info(
                "No hashes or filename provided for ScreenScraper lookup. "
                "At least one of md5_hash, sha1_hash, crc_hash, or a filename "
                "is required."
            )
            return SSRom(ss_id=None), False

        try:
            res = await self.ss_service.get_game_info(
                system_id=platform_ss_id,
                md5=md5_hash,
                sha1=sha1_hash,
                crc=crc_hash,
                rom_size_bytes=fs_size_bytes,
                rom_name=rom_name,
                rom_type=_get_rom_type(first_file),
            )
        except HTTPException as exc:
            # Daily quota exhausted: skip ScreenScraper for this ROM so the scan
            # falls back to the other providers.
            if not _is_daily_quota_error(exc):
                raise
            return SSRom(ss_id=None), False
        if not res:
            return SSRom(ss_id=None), False

        if _is_notgame(res):
            log.warning(
                "ScreenScraper: Received notgame entry from hash lookup, ignoring"
            )
            return SSRom(ss_id=None), True

        return build_ss_game(rom, res, metadata_locale=metadata_locale), False

    async def get_rom(
        self,
        rom: Rom,
        file_name: str,
        platform_ss_id: int,
        *,
        metadata_locale: str | None = None,
        descriptions_only: bool = False,
        ps3_title_id: str | None = None,
        ps3_title_id_conflict: bool = False,
        ps3_serial_only: bool = False,
    ) -> SSRom:
        if descriptions_only:
            return (
                await self.get_rom_by_id(
                    rom,
                    rom.ss_id,
                    metadata_locale=metadata_locale,
                    descriptions_only=True,
                )
                if rom.ss_id
                else cast(SSRom, {})
            )

        from handler.filesystem import fs_rom_handler

        if not self.is_enabled():
            return SSRom(ss_id=None)

        if not platform_ss_id:
            return SSRom(ss_id=None)

        ss_id_from_tag = self.extract_ss_id_from_filename(file_name)
        if ss_id_from_tag:
            log.debug(f"Found ScreenScraper ID tag in filename: {ss_id_from_tag}")
            rom_by_id = await self.get_rom_by_id(
                rom, ss_id_from_tag, metadata_locale=metadata_locale
            )
            if rom_by_id["ss_id"]:
                log.debug(
                    f"Successfully matched ROM by ScreenScraper ID tag: {file_name} -> {ss_id_from_tag}"
                )
                return rom_by_id
            else:
                log.warning(
                    f"ScreenScraper ID {ss_id_from_tag} from filename tag not found in ScreenScraper"
                )

        # PS3 serials are release identifiers, not catalog identity keys.
        # Conflicting release evidence cannot authorize an exact provider lookup.
        # Successful exact results remain more precise than title search, while
        # missing/failed results retain the existing fallback.
        if platform_ss_id == PS3_SS_ID:
            serial_number = (
                None
                if ps3_title_id_conflict
                else (
                    ps3_title_id
                    if ps3_title_id is not None
                    else extract_ps3_serial(file_name)
                )
            )
            if serial_number:
                try:
                    exact = await self.ss_service.get_game_info(
                        system_id=platform_ss_id,
                        serial_number=serial_number,
                    )
                except HTTPException as exc:
                    if not _is_daily_quota_error(exc):
                        raise
                    exact = None
                if exact and not _is_notgame(exact):
                    return build_ss_game(rom, exact, metadata_locale=metadata_locale)
            if ps3_serial_only:
                return SSRom(ss_id=None)

        search_term = prepare_ps3_serial_title_term(
            fs_rom_handler.get_file_name_with_no_tags(file_name),
            "screenscraper",
            platform_ss_id,
        )
        fallback_rom = SSRom(ss_id=None)

        if not search_term:
            return fallback_rom

        if platform_ss_id == PS3_SS_ID and serial_number:
            search_term = await self._ps3_serial_format(serial_number, search_term)
            fallback_rom = SSRom(ss_id=None, name=search_term)

        match = PS2_OPL_REGEX.match(file_name)
        if platform_ss_id == PS2_SS_ID and match:
            search_term = await self._ps2_opl_format(match, search_term)
            fallback_rom = SSRom(ss_id=None, name=search_term)

        match = SONY_SERIAL_REGEX.search(file_name)
        if platform_ss_id == PS1_SS_ID and match:
            search_term = await self._ps1_serial_format(match, search_term)
            fallback_rom = SSRom(ss_id=None, name=search_term)

        if platform_ss_id == PS2_SS_ID and match:
            search_term = await self._ps2_serial_format(match, search_term)
            fallback_rom = SSRom(ss_id=None, name=search_term)

        if platform_ss_id == PSP_SS_ID and match:
            search_term = await self._psp_serial_format(match, search_term)
            fallback_rom = SSRom(ss_id=None, name=search_term)

        match = SWITCH_TITLEDB_REGEX.search(file_name)
        if platform_ss_id == SWITCH_SS_ID and match:
            search_term, index_entry = await self._switch_titledb_format(
                match, search_term
            )
            if index_entry:
                fallback_rom = SSRom(
                    ss_id=None,
                    name=index_entry["name"],
                    summary=index_entry.get("description", ""),
                    url_cover=index_entry.get("iconUrl", ""),
                    url_manual=index_entry.get("iconUrl", ""),
                    url_screenshots=index_entry.get("screenshots", None) or [],
                )

        match = SWITCH_PRODUCT_ID_REGEX.search(file_name)
        if platform_ss_id == SWITCH_SS_ID and match:
            search_term, index_entry = await self._switch_productid_format(
                match, search_term
            )
            if index_entry:
                fallback_rom = SSRom(
                    ss_id=None,
                    name=index_entry["name"],
                    summary=index_entry.get("description", ""),
                    url_cover=index_entry.get("iconUrl", ""),
                    url_manual=index_entry.get("iconUrl", ""),
                    url_screenshots=index_entry.get("screenshots", None) or [],
                )

        # Support for MAME arcade filename format
        if platform_ss_id in ARCADES_SS_IDS:
            search_term = await self._mame_format(search_term)
            fallback_rom = SSRom(ss_id=None, name=search_term)

        # Support for ScummVM filename format
        scummvm_platform = self.get_platform(UPS.SCUMMVM)
        if platform_ss_id == scummvm_platform.get("ss_id"):
            search_term = await self._scummvm_format(search_term)
            fallback_rom = SSRom(ss_id=None, name=search_term)

        ## SS API requires punctuation to match
        normalized_search_term = self.normalize_search_term(
            search_term, remove_punctuation=False
        )
        try:
            res = await self._search_rom(
                self.SEARCH_TERM_NORMALIZER.sub(" - ", normalized_search_term),
                platform_ss_id,
            )

            # SS API doesn't handle some special characters well
            if not res and " : " in search_term:
                terms = re.split(self.SEARCH_TERM_SPLIT_PATTERN, search_term)
                res = await self._search_rom(
                    terms[-1], platform_ss_id, split_game_name=True
                )
        except HTTPException as exc:
            # Daily quota exhausted: fall back to the name-only match (if any).
            if not _is_daily_quota_error(exc):
                raise
            return fallback_rom

        if not res or not res.get("id"):
            return fallback_rom

        return build_ss_game(
            rom,
            res,
            metadata_locale=metadata_locale,
            descriptions_only=descriptions_only,
        )

    async def get_rom_by_id(
        self,
        rom: Rom,
        ss_id: int,
        *,
        metadata_locale: str | None = None,
        descriptions_only: bool = False,
    ) -> SSRom:
        empty = cast(SSRom, {} if descriptions_only else {"ss_id": None})
        if not self.is_enabled() or type(ss_id) is not int or ss_id <= 0:
            return empty
        if descriptions_only and getattr(rom, "ss_id", None) != ss_id:
            return empty
        try:
            res = await self.ss_service.get_game_info(game_id=ss_id)
        except HTTPException as exc:
            if not descriptions_only and not _is_daily_quota_error(exc):
                raise
            return empty
        except (TimeoutError, ValueError, TypeError, AttributeError):
            if not descriptions_only:
                raise
            return empty
        if not isinstance(res, dict) or valid_ss_id(res.get("id")) != ss_id:
            return empty
        return build_ss_game(
            rom,
            res,
            metadata_locale=metadata_locale,
            descriptions_only=descriptions_only,
        )
