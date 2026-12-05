"""IGDB provider facade, keeping the established handler import surface stable."""

import re
from collections.abc import Awaitable, Callable
from typing import Final, Mapping

import pydash

from adapters.services.igdb import (
    IGDB_PLATFORM_LIST,
    IGDB_PLATFORM_VERSIONS,
    IGDBService,
)
from adapters.services.igdb_types import Game, GameType
from config import IGDB_CLIENT_ID, IGDB_CLIENT_SECRET
from logger.logger import log
from models.rom import Rom

from .base_handler import (
    PS2_OPL_REGEX,
    SONY_SERIAL_REGEX,
    SWITCH_PRODUCT_ID_REGEX,
    SWITCH_TITLEDB_REGEX,
    MetadataHandler,
)
from .base_handler import UniversalPlatformSlug as UPS
from .igdb_auth import TwitchAuth
from .igdb_contracts import (
    IGDB_AGE_RATING_ORGS,
    IGDB_AGE_RATINGS,
    IGDB_PLATFORM_CATEGORIES,
    IGDBAgeRating,
    IGDBMetadata,
    IGDBMetadataCompanyRole,
    IGDBMetadataFacet,
    IGDBMetadataMultiplayerMode,
    IGDBMetadataPlatform,
    IGDBPlatform,
    IGDBProviderMedia,
    IGDBProviderMediaItem,
    IGDBRelatedGame,
    IGDBRom,
)
from .igdb_rom_builder import (
    REGION_TO_IGDB_LOCALE,
    WINDOWS_IGDB_ID,
)
from .igdb_rom_builder import _is_steam_external_game as is_steam_external_game
from .igdb_rom_builder import _localized_data as extract_localized_data
from .igdb_rom_builder import _metadata as extract_metadata_from_igdb_rom
from .igdb_rom_builder import _player_count as derive_player_count
from .igdb_rom_builder import _related_game as build_related_game
from .igdb_rom_builder import _steam_id as extract_steam_id
from .igdb_rom_builder import (
    build_igdb_rom,
    get_igdb_preferred_locale,
)
from .igdb_search import (
    EXACT_MATCH_SCORE,
    FAMICOM_IGDB_ID,
    GAMES_FIELDS,
    IGDB_TAG_REGEX,
    NES_IGDB_ID,
    SEARCH_FIELDS,
    SNES_IGDB_ID,
    SUPER_FAMICOM_IGDB_ID,
)
from .igdb_search import build_platforms_where as _build_platforms_where
from .igdb_search import (
    index_games_by_searchable_name as _index_games_by_searchable_name,
)
from .igdb_search import platform_igdb_ids_with_twin as _platform_igdb_ids_with_twin
from .sony_serials import prepare_ps3_serial_title_term

__all__ = (
    "ARCADE_IGDB_IDS",
    "EXACT_MATCH_SCORE",
    "FAMICOM_IGDB_ID",
    "GAMES_FIELDS",
    "IGDBHandler",
    "IGDBPlatform",
    "IGDBRom",
    "IGDB_AGE_RATING_ORGS",
    "IGDB_AGE_RATINGS",
    "IGDB_PLATFORM_CATEGORIES",
    "IGDB_PLATFORM_LIST",
    "IGDB_PLATFORM_VERSIONS",
    "IGDB_TAG_REGEX",
    "IGDBAgeRating",
    "IGDBMetadata",
    "IGDBMetadataCompanyRole",
    "IGDBMetadataFacet",
    "IGDBMetadataMultiplayerMode",
    "IGDBMetadataPlatform",
    "IGDBProviderMedia",
    "IGDBProviderMediaItem",
    "IGDBRelatedGame",
    "NES_IGDB_ID",
    "PS1_IGDB_ID",
    "PS2_IGDB_ID",
    "PSP_IGDB_ID",
    "REGION_TO_IGDB_LOCALE",
    "SEARCH_FIELDS",
    "SNES_IGDB_ID",
    "SUPER_FAMICOM_IGDB_ID",
    "SWITCH_IGDB_ID",
    "TwitchAuth",
    "WINDOWS_IGDB_ID",
    "_build_platforms_where",
    "_platform_igdb_ids_with_twin",
    "build_igdb_rom",
    "build_related_game",
    "derive_player_count",
    "extract_localized_data",
    "extract_metadata_from_igdb_rom",
    "extract_steam_id",
    "get_igdb_preferred_locale",
    "is_steam_external_game",
)

SwitchTitleFormatter = Callable[
    [re.Match[str], str], Awaitable[tuple[str, Mapping[str, object] | None]]
]

PS1_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.PSX]["id"]
PS2_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.PS2]["id"]
PSP_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.PSP]["id"]
SWITCH_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.SWITCH]["id"]
ARCADE_IGDB_IDS: Final = [
    IGDB_PLATFORM_LIST[platform]["id"]
    for platform in (UPS.ARCADE, UPS.NEOGEOAES, UPS.NEOGEOMVS)
]


class IGDBHandler(MetadataHandler):
    def __init__(self) -> None:
        self.igdb_service = IGDBService(twitch_auth=TwitchAuth())
        self.pagination_limit = 200

    @classmethod
    def is_enabled(cls) -> bool:
        return bool(IGDB_CLIENT_ID and IGDB_CLIENT_SECRET)

    @staticmethod
    def extract_igdb_id_from_filename(fs_name: str) -> int | None:
        match = IGDB_TAG_REGEX.search(fs_name)
        return int(match.group(1)) if match else None

    def _is_prefix_superset_match(self, search_term: str, candidate_name: str) -> bool:
        search_tokens = self.normalize_search_term(search_term).split()
        candidate_tokens = self.normalize_search_term(candidate_name).split()
        if not search_tokens or not candidate_tokens:
            return False
        shorter, longer = sorted((search_tokens, candidate_tokens), key=len)
        return len(shorter) < len(longer) and longer[: len(shorter)] == shorter

    async def _search_rom(
        self, search_term: str, platform_igdb_id: int, with_game_type: bool = False
    ) -> Game | None:
        if not platform_igdb_id:
            return None
        categories = (
            GameType.EXPANDED_GAME,
            GameType.MAIN_GAME,
            GameType.PORT,
            GameType.REMAKE,
            GameType.REMASTER,
            GameType.STANDALONE_EXPANSION,
        )
        game_type_filter = (
            f"& game_type=({','.join(map(str, categories))})" if with_game_type else ""
        )
        base_where = _build_platforms_where(platform_igdb_id)
        if self.get_platform(UPS.SCUMMVM)["igdb_id"] == platform_igdb_id:
            base_where = f"keywords=[{platform_igdb_id}]"
        roms = await self.igdb_service.list_games(
            search_term=search_term,
            fields=GAMES_FIELDS,
            where=f"{base_where} {game_type_filter}",
            limit=self.pagination_limit,
        )
        games_by_name = _index_games_by_searchable_name(roms)
        best_match, best_score = self.find_best_match(search_term, list(games_by_name))
        if best_match is not None and (
            best_score >= EXACT_MATCH_SCORE
            or not self._is_prefix_superset_match(search_term, best_match)
        ):
            log.debug(
                "Found match for '%s' -> '%s' (score: %.3f)",
                search_term,
                best_match,
                best_score,
            )
            return games_by_name[best_match]
        extra_roms: list[Game] = []
        if game_type_filter:
            extra_roms.extend(
                await self.igdb_service.list_games(
                    search_term=search_term,
                    fields=GAMES_FIELDS,
                    where=base_where,
                    limit=self.pagination_limit,
                )
            )
        expanded = await self.igdb_service.search(
            fields=SEARCH_FIELDS,
            where=f'{_build_platforms_where(platform_igdb_id, field="game.platforms")} & (name ~ *"{search_term}"* | alternative_name ~ *"{search_term}"*)',
            limit=self.pagination_limit,
        )
        game_ids = list(
            dict.fromkeys(
                game_id
                for result in expanded
                if (game := result.get("game"))
                and (game_id := game.get("id")) is not None
            )
        )
        if game_ids:
            extra_roms.extend(
                await self.igdb_service.list_games(
                    fields=GAMES_FIELDS,
                    where=f"({' | '.join(f'id={game_id}' for game_id in game_ids)})",
                    limit=self.pagination_limit,
                )
            )
        if extra_roms:
            games_by_name = _index_games_by_searchable_name(roms + extra_roms)
            best_match, best_score = self.find_best_match(
                search_term, list(games_by_name)
            )
        if best_match:
            log.debug(
                "Found match for '%s' -> '%s' (score: %.3f)",
                search_term,
                best_match,
                best_score,
            )
            return games_by_name[best_match]
        return None

    async def heartbeat(self) -> bool:
        if not self.is_enabled():
            return False
        try:
            return bool(await self.igdb_service.list_games(fields=["id"], limit=1))
        except Exception as error:
            log.error("Error checking IGDB API: %s", error)
            return False

    def get_platform(self, slug: str) -> IGDBPlatform:
        if slug in IGDB_PLATFORM_LIST:
            platform = IGDB_PLATFORM_LIST[UPS(slug)]
            return IGDBPlatform(
                igdb_id=platform["id"],
                slug=slug,
                igdb_slug=platform["slug"],
                name=platform["name"],
                category=platform["category"],
                generation=platform["generation"],
                family_name=platform["family_name"],
                family_slug=platform["family_slug"],
                url=platform["url"],
                url_logo=self.normalize_cover_url(platform["url_logo"]),
            )
        if slug in IGDB_PLATFORM_VERSIONS:
            version = IGDB_PLATFORM_VERSIONS[slug]
            platform = IGDB_PLATFORM_LIST[version["platform_slug"]]
            return IGDBPlatform(
                igdb_id=platform["id"],
                slug=slug,
                igdb_slug=platform["slug"],
                name=version["name"],
                category=platform["category"],
                generation=platform["generation"],
                family_name=platform["family_name"],
                family_slug=platform["family_slug"],
                url=version["url"],
                url_logo=self.normalize_cover_url(
                    version["url_logo"] or platform["url_logo"]
                ),
            )
        return IGDBPlatform(igdb_id=None, slug=slug)

    async def get_rom(self, rom: Rom, fs_name: str, platform_igdb_id: int) -> IGDBRom:
        from handler.filesystem import fs_rom_handler

        if not self.is_enabled() or not platform_igdb_id:
            return IGDBRom(igdb_id=None)
        if tag_id := self.extract_igdb_id_from_filename(fs_name):
            matched = await self.get_rom_by_id(rom, tag_id)
            if matched["igdb_id"]:
                return matched
            log.warning("IGDB ID %s from filename tag not found in IGDB", tag_id)
        search_term = prepare_ps3_serial_title_term(
            fs_rom_handler.get_file_name_with_no_tags(fs_name), "igdb", platform_igdb_id
        )
        fallback = IGDBRom(igdb_id=None)
        match = PS2_OPL_REGEX.match(fs_name)
        if platform_igdb_id == PS2_IGDB_ID and match:
            search_term = await self._ps2_opl_format(match, search_term)
            fallback = IGDBRom(igdb_id=None, name=search_term)
        match = SONY_SERIAL_REGEX.search(fs_name)
        for platform, formatter in (
            (PS1_IGDB_ID, self._ps1_serial_format),
            (PS2_IGDB_ID, self._ps2_serial_format),
            (PSP_IGDB_ID, self._psp_serial_format),
        ):
            if platform_igdb_id == platform and match:
                search_term = await formatter(match, search_term)
                fallback = IGDBRom(igdb_id=None, name=search_term)
        switch_formatters: tuple[tuple[re.Pattern[str], SwitchTitleFormatter], ...] = (
            (SWITCH_TITLEDB_REGEX, self._switch_titledb_format),
            (SWITCH_PRODUCT_ID_REGEX, self._switch_productid_format),
        )
        for regex, switch_formatter in switch_formatters:
            if platform_igdb_id == SWITCH_IGDB_ID and (match := regex.search(fs_name)):
                search_term, entry = await switch_formatter(match, search_term)
                if entry:
                    name = entry.get("name")
                    description = entry.get("description")
                    icon_url = entry.get("iconUrl")
                    screenshots = entry.get("screenshots")
                    fallback = IGDBRom(
                        igdb_id=None,
                        name=name if isinstance(name, str) else search_term,
                        summary=description if isinstance(description, str) else "",
                        url_cover=icon_url if isinstance(icon_url, str) else "",
                        url_screenshots=(
                            [url for url in screenshots if isinstance(url, str)]
                            if isinstance(screenshots, list)
                            else []
                        ),
                    )
        if platform_igdb_id in ARCADE_IGDB_IDS:
            search_term = await self._mame_format(search_term)
            fallback = IGDBRom(igdb_id=None, name=search_term)
        if platform_igdb_id == self.get_platform(UPS.SCUMMVM).get("igdb_id"):
            search_term = await self._scummvm_format(search_term)
            fallback = IGDBRom(igdb_id=None, name=search_term)
        search_term = self.normalize_search_term(search_term)
        result = await self._search_rom(
            search_term, platform_igdb_id, with_game_type=True
        ) or await self._search_rom(search_term, platform_igdb_id)
        return (
            build_igdb_rom(
                self, result, get_igdb_preferred_locale(rom), platform_igdb_id
            )
            if result
            else fallback
        )

    async def get_rom_by_id(self, rom: Rom, igdb_id: int) -> IGDBRom:
        if not self.is_enabled():
            return IGDBRom(igdb_id=None)
        roms = await self.igdb_service.list_games(
            fields=GAMES_FIELDS, where=f"id={igdb_id}", limit=self.pagination_limit
        )
        return (
            build_igdb_rom(self, roms[0], get_igdb_preferred_locale(rom), None)
            if roms
            else IGDBRom(igdb_id=None)
        )

    async def get_matched_rom_by_id(self, rom: Rom, igdb_id: int) -> IGDBRom | None:
        result = await self.get_rom_by_id(rom, igdb_id) if self.is_enabled() else None
        return result if result and result["igdb_id"] else None

    async def get_matched_roms_by_name(
        self, rom: Rom, search_term: str, platform_igdb_id: int | None
    ) -> list[IGDBRom]:
        if not self.is_enabled() or not platform_igdb_id:
            return []
        matched = await self.igdb_service.list_games(
            search_term=search_term,
            fields=GAMES_FIELDS,
            where=_build_platforms_where(platform_igdb_id),
            limit=self.pagination_limit,
        )
        alternatives = await self.igdb_service.search(
            fields=SEARCH_FIELDS,
            where=f'{_build_platforms_where(platform_igdb_id, field="game.platforms")} & (name ~ *"{search_term}"* | alternative_name ~ *"{search_term}"*)',
            limit=self.pagination_limit,
        )
        if alternatives:
            ids = " | ".join(
                (
                    f'id={pydash.get(entry, "game.id", "")}'
                    if "game" in entry
                    else f'id={entry.get("id", "")}'
                )
                for entry in alternatives
            )
            matched.extend(
                await self.igdb_service.list_games(
                    fields=GAMES_FIELDS, where=ids, limit=self.pagination_limit
                )
            )
        unique: dict[int, Game] = {}
        for entry in matched:
            unique.setdefault(entry["id"], entry)
        locale = get_igdb_preferred_locale(rom)
        return [
            build_igdb_rom(self, entry, locale, platform_igdb_id)
            for entry in unique.values()
        ]
