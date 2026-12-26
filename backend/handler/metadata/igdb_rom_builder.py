"""Normalize IGDB game records into the provider's internal ROM contract."""

from collections.abc import Mapping, Sequence
from typing import Protocol, cast

import pydash

from adapters.services.igdb import IGDB_PLATFORM_LIST
from adapters.services.igdb_types import Game, mark_expanded, mark_list_expanded
from config.config_manager import config_manager as cm
from handler.filesystem.base_handler import region_name_to_provider_shortcode
from logger.logger import log
from models.rom import Rom

from .base_handler import UniversalPlatformSlug as UPS
from .igdb_contracts import (
    IGDB_AGE_RATINGS,
    IGDBMetadata,
    IGDBMetadataCompanyRole,
    IGDBMetadataFacet,
    IGDBMetadataMultiplayerMode,
    IGDBMetadataPlatform,
    IGDBProviderMediaItem,
    IGDBProviderMediaValue,
    IGDBRelatedGame,
    IGDBRom,
)

WINDOWS_IGDB_ID = IGDB_PLATFORM_LIST[UPS.WIN]["id"]
REGION_TO_IGDB_LOCALE: dict[str, str | None] = {
    "us": None,
    "wor": None,
    "eu": "EU",
    "jp": "ja-JP",
    "kr": "ko-KR",
    "cn": "zh-CN",
    "tw": "zh-TW",
}


class NormalizingHandler(Protocol):
    def normalize_cover_url(self, url: str) -> str: ...


def _expanded_list[T](values: list[T | int]) -> list[T]:
    assert mark_list_expanded(values)
    return values


def _is_steam_external_game(external_game: object) -> bool:
    if not isinstance(external_game, dict):
        return False
    if external_game.get("category") == 1:
        return True
    source = external_game.get("external_game_source")
    return isinstance(source, dict) and (
        source.get("id") == 1 or source.get("name", "").casefold() == "steam"
    )


def _steam_id(external_games: object) -> int | None:
    if not isinstance(external_games, list):
        return None
    for external_game in external_games:
        if not isinstance(external_game, dict) or not _is_steam_external_game(
            external_game
        ):
            continue
        value = external_game.get("uid")
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
        if isinstance(value, str) and value.isdecimal() and int(value) > 0:
            return int(value)
    return None


def _related_game(
    handler: NormalizingHandler, rom: Game, game_type: str
) -> IGDBRelatedGame:
    cover = rom.get("cover")
    assert mark_expanded(cover)
    related = IGDBRelatedGame(
        id=rom["id"],
        slug=rom.get("slug", ""),
        name=rom.get("name", ""),
        cover_url=handler.normalize_cover_url(
            (cover.get("url", "") if cover else "").replace("t_thumb", "t_1080p")
        ),
        type=game_type,
    )
    if steam_id := _steam_id(rom.get("external_games", [])):
        related["steam_id"] = steam_id
    return related


def _facet_options(records: Sequence[Mapping[str, object]]) -> list[IGDBMetadataFacet]:
    options: list[IGDBMetadataFacet] = []
    seen_ids: set[str] = set()
    for record in records:
        raw_id, label = record.get("id"), record.get("name")
        if (
            type(raw_id) is not int
            or raw_id <= 0
            or not isinstance(label, str)
            or not (normalized := label.strip())
        ):
            continue
        identifier = f"igdb:{raw_id}"
        if identifier not in seen_ids:
            seen_ids.add(identifier)
            options.append(
                IGDBMetadataFacet(id=identifier, label=normalized, source="igdb")
            )
    return options


def _named_values(
    records: Sequence[Mapping[str, object]],
    role: str | None = None,
    company: bool = False,
) -> list[str]:
    values: list[str] = []
    for record in records:
        if role is not None and record.get(role) is not True:
            continue
        value = record.get("company") if company else record
        if (
            isinstance(value, dict)
            and isinstance(name := value.get("name"), str)
            and (normalized := name.strip())
            and normalized not in values
        ):
            values.append(normalized)
    return values


def _company_roles(
    records: Sequence[Mapping[str, object]],
) -> list[IGDBMetadataCompanyRole]:
    roles: list[IGDBMetadataCompanyRole] = []
    indexes: dict[tuple[int | None, str], int] = {}
    for record in records:
        company = record.get("company")
        if (
            not isinstance(company, dict)
            or not isinstance(name := company.get("name"), str)
            or not (normalized := name.strip())
        ):
            continue
        raw_id = company.get("id")
        company_id = raw_id if type(raw_id) is int and raw_id > 0 else None
        key = (company_id, normalized)
        record_roles = [
            name
            for name in ("developer", "publisher", "porting", "supporting")
            if record.get(name) is True
        ]
        if key not in indexes:
            indexes[key] = len(roles)
            roles.append(
                IGDBMetadataCompanyRole(
                    id=company_id, name=normalized, roles=record_roles
                )
            )
        else:
            existing = roles[indexes[key]]["roles"]
            existing.extend(role for role in record_roles if role not in existing)
    return roles


def _player_count(
    modes: list[IGDBMetadataMultiplayerMode], platform_id: int | None
) -> str:
    relevant = [
        mode
        for mode in modes
        if not platform_id or mode["platform"].get("igdb_id") == platform_id
    ]
    maximum = 1
    for mode in relevant:
        if any(
            mode.get(key, False)
            for key in (
                "campaigncoop",
                "lancoop",
                "offlinecoop",
                "onlinecoop",
                "dropin",
            )
        ):
            maximum = max(maximum, 2)
        maximum = max(
            maximum,
            mode.get("offlinecoopmax", 0),
            mode.get("onlinecoopmax", 0),
            mode.get("offlinemax", 0),
            mode.get("onlinemax", 0),
        )
    return f"1-{maximum}" if maximum > 1 else "1"


def _metadata(
    handler: NormalizingHandler, rom: Game, platform_id: int | None
) -> IGDBMetadata:
    (
        age_ratings,
        alternative_names,
        collections,
        dlcs,
        expanded_games,
        expansions,
        franchises,
        game_modes,
        genres,
        companies,
        platforms,
        multiplayer_modes,
        ports,
        remakes,
        remasters,
        release_dates,
        similar_games,
        themes,
        videos,
    ) = (
        _expanded_list(rom.get("age_ratings", [])),
        _expanded_list(rom.get("alternative_names", [])),
        _expanded_list(rom.get("collections", [])),
        _expanded_list(rom.get("dlcs", [])),
        _expanded_list(rom.get("expanded_games", [])),
        _expanded_list(rom.get("expansions", [])),
        _expanded_list(rom.get("franchises", [])),
        _expanded_list(rom.get("game_modes", [])),
        _expanded_list(rom.get("genres", [])),
        _expanded_list(rom.get("involved_companies", [])),
        _expanded_list(rom.get("platforms", [])),
        _expanded_list(rom.get("multiplayer_modes", [])),
        _expanded_list(rom.get("ports", [])),
        _expanded_list(rom.get("remakes", [])),
        _expanded_list(rom.get("remasters", [])),
        _expanded_list(rom.get("release_dates", [])),
        _expanded_list(rom.get("similar_games", [])),
        _expanded_list(rom.get("themes", [])),
        _expanded_list(rom.get("videos", [])),
    )
    franchise = rom.get("franchise")
    assert mark_expanded(franchise)
    genre_options, theme_options = _facet_options(genres), _facet_options(themes)
    modes: list[IGDBMetadataMultiplayerMode] = []
    for mode in multiplayer_modes:
        platform = mode.get("platform")
        modes.append(
            IGDBMetadataMultiplayerMode(
                campaigncoop=mode.get("campaigncoop", False),
                dropin=mode.get("dropin", False),
                lancoop=mode.get("lancoop", False),
                offlinecoop=mode.get("offlinecoop", False),
                offlinecoopmax=mode.get("offlinecoopmax", 0),
                offlinemax=mode.get("offlinemax", 0),
                onlinecoop=mode.get("onlinecoop", False),
                onlinecoopmax=mode.get("onlinecoopmax", 0),
                onlinemax=mode.get("onlinemax", 0),
                splitscreen=mode.get("splitscreen", False),
                splitscreenonline=mode.get("splitscreenonline", False),
                platform=IGDBMetadataPlatform(
                    igdb_id=(
                        platform.get("id", -1) if isinstance(platform, dict) else -1
                    ),
                    name=platform.get("name", "") if isinstance(platform, dict) else "",
                ),
            )
        )
    developers = _named_values(companies, "developer", True)
    metadata = IGDBMetadata(
        youtube_video_id=videos[0].get("video_id") if videos else None,
        total_rating=str(round(rom.get("total_rating", 0.0), 2)),
        aggregated_rating=str(round(rom.get("aggregated_rating", 0.0), 2)),
        first_release_date=rom.get("first_release_date"),
        genres=[entry.get("name", "") for entry in genres if entry.get("name")],
        genre_ids=[entry["id"] for entry in genre_options],
        genre_options=genre_options,
        franchises=pydash.compact(
            [franchise.get("name") if franchise else None]
            + [entry.get("name", "") for entry in franchises if entry.get("name")]
        ),
        alternative_names=[
            entry.get("name", "") for entry in alternative_names if entry.get("name")
        ],
        collections=[
            entry.get("name", "") for entry in collections if entry.get("name")
        ],
        companies=_named_values(companies, company=True),
        main_developer=developers[0] if developers else None,
        publishers=_named_values(companies, "publisher", True),
        themes=_named_values(themes),
        theme_ids=[entry["id"] for entry in theme_options],
        theme_options=theme_options,
        company_roles=_company_roles(companies),
        pc_release_date=next(
            (
                entry["date"]
                for entry in release_dates
                if isinstance(entry.get("date"), int)
                and not isinstance(entry.get("date"), bool)
                and isinstance(entry.get("platform"), dict)
                and entry["platform"].get("id") == WINDOWS_IGDB_ID
            ),
            None,
        ),
        game_modes=[entry.get("name", "") for entry in game_modes if entry.get("name")],
        age_ratings=[
            IGDB_AGE_RATINGS[entry["rating_category"]]
            for entry in age_ratings
            if entry.get("rating_category") in IGDB_AGE_RATINGS
        ],
        platforms=[
            IGDBMetadataPlatform(igdb_id=entry["id"], name=entry.get("name", ""))
            for entry in platforms
        ],
        multiplayer_modes=modes,
        player_count=_player_count(modes, platform_id),
        expansions=[_related_game(handler, entry, "expansion") for entry in expansions],
        dlcs=[_related_game(handler, entry, "dlc") for entry in dlcs],
        remasters=[_related_game(handler, entry, "remaster") for entry in remasters],
        remakes=[_related_game(handler, entry, "remake") for entry in remakes],
        expanded_games=[
            _related_game(handler, entry, "expanded") for entry in expanded_games
        ],
        ports=[_related_game(handler, entry, "port") for entry in ports],
        similar_games=[
            _related_game(handler, entry, "similar") for entry in similar_games
        ],
    )
    return metadata


def _preferred_locale(rom: Rom | None) -> str | None:
    priority = [region.lower() for region in cm.get_config().SCAN_REGION_PRIORITY]
    if rom is not None and isinstance(rom.regions, list):
        regions = [
            code
            for region in rom.regions
            if (code := region_name_to_provider_shortcode(region))
            in REGION_TO_IGDB_LOCALE
        ]
        regions.sort(
            key=lambda code: priority.index(code) if code in priority else len(priority)
        )
        if regions:
            return REGION_TO_IGDB_LOCALE[regions[0]]
    return next(
        (
            REGION_TO_IGDB_LOCALE[region]
            for region in priority
            if region in REGION_TO_IGDB_LOCALE
        ),
        None,
    )


def _localized_data(rom: Game, preferred_locale: str | None) -> tuple[str, str]:
    default_name, default_cover = rom.get("name", ""), pydash.get(rom, "cover.url", "")
    if not preferred_locale:
        return default_name, default_cover
    localizations = rom.get("game_localizations", [])
    assert mark_list_expanded(localizations)
    for localization in localizations:
        region = localization.get("region")
        assert mark_expanded(region)
        if isinstance(region, dict) and region.get("identifier") == preferred_locale:
            cover = localization.get("cover")
            assert mark_expanded(cover)
            cover_url = cover.get("url", "") if cover else ""
            return localization.get("name") or default_name, cover_url or default_cover
    log.warning(
        "IGDB locale '%s' not found for '%s', using default",
        preferred_locale,
        default_name,
    )
    return default_name, default_cover


def build_igdb_rom(
    handler: NormalizingHandler,
    rom: Game,
    preferred_locale: str | None,
    platform_igdb_id: int | None,
) -> IGDBRom:
    screenshots, artworks = rom.get("screenshots", []), rom.get("artworks", [])
    assert mark_list_expanded(screenshots)
    assert mark_list_expanded(artworks)
    name, cover_url = _localized_data(rom, preferred_locale)

    def media(items: Sequence[Mapping[str, object]]) -> list[IGDBProviderMediaItem]:
        return [
            {
                "id": str(item["id"]),
                "url": handler.normalize_cover_url(str(item["url"])).replace(
                    "t_thumb", "t_720p"
                ),
            }
            for item in items
            if isinstance(item.get("id"), (str, int))
            and isinstance(item.get("url"), str)
        ]

    normalized_screenshots, normalized_artworks = media(screenshots), media(artworks)
    metadata = _metadata(handler, rom, platform_igdb_id)
    metadata["provider_media"] = {
        "url_covers": [],
        "url_screenshots": cast(list[IGDBProviderMediaValue], normalized_screenshots),
        "url_artworks": cast(list[IGDBProviderMediaValue], normalized_artworks),
    }
    cover = rom.get("cover")
    if (
        cover_url
        and isinstance(cover, Mapping)
        and isinstance(cover_id := cover.get("id"), (str, int))
    ):
        metadata["provider_media"]["url_covers"] = [
            {
                "id": str(cover_id),
                "url": handler.normalize_cover_url(cover_url).replace(
                    "t_thumb", "t_1080p"
                ),
            }
        ]
    result = IGDBRom(
        igdb_id=rom["id"],
        slug=rom.get("slug", ""),
        name=name,
        summary=rom.get("summary", ""),
        url_cover=handler.normalize_cover_url(cover_url).replace("t_thumb", "t_1080p"),
        url_screenshots=[item["url"] for item in normalized_screenshots],
        url_artworks=[item["url"] for item in normalized_artworks],
        igdb_metadata=metadata,
    )
    # An IGDB external-game reference can help IGDB describe a related title,
    # but it is not an operator confirmation of a separate Steam identity.
    # In particular, manual matching merges this result into the selected
    # provider payload. Returning the ID here would silently overwrite the
    # explicit Steam selection. Scan enrichment resolves Steam separately
    # through its selected-source policy.
    return result


def get_igdb_preferred_locale(rom: Rom | None = None) -> str | None:
    return _preferred_locale(rom)
