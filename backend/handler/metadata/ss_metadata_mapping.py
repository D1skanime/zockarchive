"""ScreenScraper metadata mapping built on the public media extraction helper."""

from __future__ import annotations

import html
from datetime import datetime, timezone
from typing import NotRequired, TypedDict, cast

import pydash

from adapters.services.screenscraper_types import SSGame, SSGameDate
from config.config_manager import MetadataMediaType
from models.rom import Rom

from .base_handler import BaseRom
from .ss_descriptions import (
    SSDescriptionVariant,
    accepted_synopsis,
    merge_ss_metadata,
    select_summary,
    valid_ss_id,
)
from .ss_media import SSMetadataMedia, extract_media_from_ss_game
from .ss_scan_state import (
    get_preferred_media_types,
    get_preferred_regions,
    get_taxonomy_languages,
)


class SSAgeRating(TypedDict):
    rating: str
    category: str


class SSMetadata(SSMetadataMedia):
    ss_score: str | None
    text_variants: NotRequired[dict[str, SSDescriptionVariant]]
    first_release_date: int | None
    alternative_names: list[str]
    age_ratings: list[SSAgeRating]
    companies: list[str]
    franchises: list[str]
    game_modes: list[str]
    genres: list[str]
    player_count: str


class SSRom(BaseRom):
    ss_id: int | None
    ss_metadata: NotRequired[SSMetadata]


def extract_metadata_from_ss_rom(rom: Rom, game: SSGame) -> SSMetadata:
    taxonomy_languages = get_taxonomy_languages()

    def _normalize_score(score: str) -> str:
        """Normalize the score to be between 0 and 10 because for some reason Screenscraper likes to rate over 20."""
        try:
            return str(int(score) / 2)
        except (ValueError, TypeError):
            return ""

    def _parse_date(date_text: str) -> int | None:
        # Release dates are date-only, so pin them to UTC midnight; a naive
        # `.timestamp()` would read them as local time and shift by the host's
        # UTC offset.
        try:
            dt = datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            try:
                dt = datetime.strptime(date_text, "%Y")
            except ValueError:
                return None
        return int(dt.replace(tzinfo=timezone.utc).timestamp())

    def _get_lowest_date(dates: list[SSGameDate]) -> int | None:
        if not dates:
            return None

        for region in get_preferred_regions(rom):
            region_dates = sorted(
                (d for d in dates if d.get("region", "unk") == region),
                key=lambda v: v.get("text", ""),
            )
            for region_date in region_dates:
                parsed_date = _parse_date(region_date.get("text", ""))
                if parsed_date is not None:
                    return parsed_date

        for date in sorted(dates, key=lambda v: v.get("text", "")):
            parsed_date = _parse_date(date.get("text", ""))
            if parsed_date is not None:
                return parsed_date

        return None

    def _get_genres(game: SSGame) -> list[str]:
        return [
            genre_name["text"]
            for genre in game.get("genres", [])
            for genre_name in genre.get("noms", [])
            if genre_name.get("langue") == "en"
        ]

    def _get_franchises(game: SSGame) -> list[str]:
        for lang in taxonomy_languages:
            franchises = [
                franchise_name["text"]
                for franchise in game.get("familles", [])
                for franchise_name in franchise.get("noms", [])
                if franchise_name.get("langue") == lang
            ]
            if franchises:
                return franchises
        return []

    def _get_game_modes(game: SSGame) -> list[str]:
        for lang in taxonomy_languages:
            modes = [
                mode_name["text"]
                for mode in game.get("modes", [])
                for mode_name in mode.get("noms", [])
                if mode_name.get("langue") == lang
            ]
            if modes:
                return modes
        return []

    def _get_player_count(game: SSGame) -> str:
        player_count = game.get("joueurs", {}).get("text")
        if not player_count or str(player_count).lower() in ("null", "none"):
            return "1"
        return str(player_count)

    def _get_age_ratings(game: SSGame) -> list[SSAgeRating]:
        return [
            SSAgeRating(
                rating=classification["text"],
                category=classification["type"],
            )
            for classification in game.get("classifications", [])
            if classification.get("type") and classification.get("text")
        ]

    return SSMetadata(
        {
            "ss_score": _normalize_score(game.get("note", {}).get("text", "")),
            "text_variants": accepted_synopsis(game.get("synopsis")),
            "alternative_names": [name["text"] for name in game.get("noms", [])],
            "age_ratings": _get_age_ratings(game),
            "companies": pydash.compact(
                [
                    game.get("editeur", {}).get("text"),
                    game.get("developpeur", {}).get("text"),
                ]
            ),
            "genres": _get_genres(game),
            "first_release_date": _get_lowest_date(game.get("dates", [])),
            "franchises": _get_franchises(game),
            "game_modes": _get_game_modes(game),
            "player_count": _get_player_count(game),
            **extract_media_from_ss_game(rom, game),
        }
    )


def build_ss_game(
    rom: Rom,
    game: SSGame,
    *,
    metadata_locale: str | None = None,
    descriptions_only: bool = False,
) -> SSRom:
    ss_id = valid_ss_id(game.get("id"))
    if ss_id is None:
        return cast(SSRom, {} if descriptions_only else {"ss_id": None})
    incoming = accepted_synopsis(game.get("synopsis"))
    old = (
        getattr(rom, "ss_metadata", {}) if getattr(rom, "ss_id", None) == ss_id else {}
    )
    merged = merge_ss_metadata(old, {"text_variants": incoming})
    text_variants = merged.get("text_variants", {})
    if descriptions_only:
        if not incoming:
            return cast(SSRom, {})
        return cast(SSRom, {"ss_metadata": {"text_variants": text_variants}})
    ss_metadata = extract_metadata_from_ss_rom(rom, game)
    ss_metadata["text_variants"] = text_variants
    preferred_media_types = get_preferred_media_types()

    res_name = ""
    for region in get_preferred_regions(rom):
        res_name = next(
            (
                name["text"]
                for name in game.get("noms", [])
                if name.get("region", "unk") == region
            ),
            "",
        )
        if res_name:
            break

    res_summary = select_summary(text_variants, metadata_locale)

    url_cover = ss_metadata["box2d_url"]
    url_manual = (
        ss_metadata["manual_url"]
        if MetadataMediaType.MANUAL in preferred_media_types
        else None
    )
    # Title screen and fanart are stored in their own dedicated media folders
    # via their *_path entries, so they must not also land in screenshots/.
    url_screenshots = pydash.compact(
        [
            (
                ss_metadata["screenshot_url"]
                if MetadataMediaType.SCREENSHOT in preferred_media_types
                else None
            ),
        ]
    )

    ss_id = int(game["id"]) if game.get("id") is not None else None
    game_rom: SSRom = {
        "ss_id": ss_id,
        "name": html.unescape(res_name.replace(" : ", ": ")),  # Normalize colons
        "summary": res_summary,
        "url_cover": str(url_cover) if url_cover else "",
        "url_manual": str(url_manual) if url_manual else "",
        "url_screenshots": url_screenshots,
        "ss_metadata": ss_metadata,
    }

    return SSRom({k: v for k, v in game_rom.items() if v})  # type: ignore[misc]
