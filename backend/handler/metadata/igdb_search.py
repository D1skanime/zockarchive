"""IGDB search constants and helpers shared by the provider facade."""

import re
from typing import Final

from adapters.services.igdb import IGDB_PLATFORM_LIST
from adapters.services.igdb_types import Game, mark_list_expanded

from .base_handler import UniversalPlatformSlug as UPS

IGDB_TAG_REGEX = re.compile(r"\(igdb-(\d+)\)", re.IGNORECASE)
EXACT_MATCH_SCORE: Final = 1.0
SNES_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.SNES]["id"]
SUPER_FAMICOM_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.SFAM]["id"]
NES_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.NES]["id"]
FAMICOM_IGDB_ID: Final = IGDB_PLATFORM_LIST[UPS.FAMICOM]["id"]
IGDB_REGIONAL_TWIN_PLATFORMS: Final[dict[int, int]] = {
    SNES_IGDB_ID: SUPER_FAMICOM_IGDB_ID,
    SUPER_FAMICOM_IGDB_ID: SNES_IGDB_ID,
    NES_IGDB_ID: FAMICOM_IGDB_ID,
    FAMICOM_IGDB_ID: NES_IGDB_ID,
}
SEARCH_FIELDS = ("game.id", "name")
GAMES_FIELDS = (
    "id",
    "name",
    "slug",
    "summary",
    "total_rating",
    "aggregated_rating",
    "first_release_date",
    "artworks.url",
    "cover.url",
    "screenshots.url",
    "platforms.id",
    "platforms.name",
    "alternative_names.name",
    "genres.name",
    "franchise.name",
    "franchises.name",
    "collections.name",
    "game_modes.name",
    "involved_companies.company.name",
    "involved_companies.supporting",
    "involved_companies.porting",
    "involved_companies.company.id",
    "involved_companies.developer",
    "involved_companies.publisher",
    "themes.name",
    "release_dates.date",
    "release_dates.platform.id",
    "external_games.category",
    "external_games.uid",
    "external_games.external_game_source.id",
    "external_games.external_game_source.name",
    "expansions.external_games",
    "dlcs.external_games",
    "expansions.external_games.category",
    "expansions.external_games.uid",
    "expansions.external_games.external_game_source.id",
    "expansions.external_games.external_game_source.name",
    "dlcs.external_games.category",
    "dlcs.external_games.uid",
    "dlcs.external_games.external_game_source.id",
    "dlcs.external_games.external_game_source.name",
    "expansions.id",
    "expansions.slug",
    "expansions.name",
    "expansions.cover.url",
    "expanded_games.id",
    "expanded_games.slug",
    "expanded_games.name",
    "expanded_games.cover.url",
    "dlcs.id",
    "dlcs.name",
    "dlcs.slug",
    "dlcs.cover.url",
    "remakes.id",
    "remakes.slug",
    "remakes.name",
    "remakes.cover.url",
    "remasters.id",
    "remasters.slug",
    "remasters.name",
    "remasters.cover.url",
    "ports.id",
    "ports.slug",
    "ports.name",
    "ports.cover.url",
    "similar_games.id",
    "similar_games.slug",
    "similar_games.name",
    "similar_games.cover.url",
    "age_ratings.rating_category",
    "videos.video_id",
    "game_localizations.id",
    "game_localizations.name",
    "game_localizations.cover.url",
    "game_localizations.region.identifier",
    "game_localizations.region.category",
    "multiplayer_modes.campaigncoop",
    "multiplayer_modes.checksum",
    "multiplayer_modes.dropin",
    "multiplayer_modes.lancoop",
    "multiplayer_modes.offlinecoop",
    "multiplayer_modes.offlinecoopmax",
    "multiplayer_modes.offlinemax",
    "multiplayer_modes.onlinecoop",
    "multiplayer_modes.onlinecoopmax",
    "multiplayer_modes.onlinemax",
    "multiplayer_modes.splitscreen",
    "multiplayer_modes.splitscreenonline",
    "multiplayer_modes.platform.id",
    "multiplayer_modes.platform.name",
)


def platform_igdb_ids_with_twin(platform_igdb_id: int) -> list[int]:
    twin = IGDB_REGIONAL_TWIN_PLATFORMS.get(platform_igdb_id)
    return [platform_igdb_id, twin] if twin is not None else [platform_igdb_id]


def build_platforms_where(platform_igdb_id: int, field: str = "platforms") -> str:
    clause = " | ".join(
        f"{field}=[{platform_id}]"
        for platform_id in platform_igdb_ids_with_twin(platform_igdb_id)
    )
    return f"({clause})" if " | " in clause else clause


def index_games_by_searchable_name(games: list[Game]) -> dict[str, Game]:
    """Index primary and localized titles without replacing primary matches."""
    index: dict[str, Game] = {}
    for game in games:
        name = game.get("name", "")
        if name and (name not in index or game["id"] < index[name]["id"]):
            index[name] = game
    for game in games:
        alternative_names = game.get("alternative_names", [])
        assert mark_list_expanded(alternative_names)
        game_localizations = game.get("game_localizations", [])
        assert mark_list_expanded(game_localizations)
        for value in alternative_names + game_localizations:
            name = value.get("name", "")
            if name and name not in index:
                index[name] = game
    return index
