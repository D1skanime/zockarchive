from __future__ import annotations

import html
from datetime import datetime, timezone
from typing import NotRequired, TypedDict, cast

import pydash

from adapters.services.screenscraper_types import SSGame, SSGameDate
from config.config_manager import MetadataMediaType
from handler.filesystem import fs_resource_handler
from models.rom import Rom, RomFile

from .base_handler import BaseRom, strip_sensitive_query_params
from .ss_descriptions import (
    SSDescriptionVariant,
    accepted_synopsis,
    merge_ss_metadata,
    select_summary,
    valid_ss_id,
)
from .ss_scan_state import (
    _ISO_EXTENSIONS,
    SENSITIVE_KEYS,
    get_preferred_media_types,
    get_preferred_regions,
    get_taxonomy_languages,
)


class SSAgeRating(TypedDict):
    rating: str
    category: str


class SSMetadataMedia(TypedDict):
    bezel_url: str | None  # bezel-16-9
    box2d_url: str | None  # box-2D
    box2d_side_url: str | None  # box-2D-side
    box2d_back_url: str | None  # box-2D-back
    box3d_url: str | None  # box-3D
    fanart_url: str | None  # fanart
    fullbox_url: str | None  # box-texture
    logo_url: str | None  # wheel-hd or wheel
    manual_url: str | None  # manual
    marquee_url: str | None  # screenmarquee
    miximage_url: str | None  # miximage1 | miximage2 | mixrbv1
    miximage_v2_url: str | None  # mixrbv2
    physical_url: str | None  # support-2D
    screenshot_url: str | None  # ss
    steamgrid_url: str | None  # steamgrid
    title_screen_url: str | None  # sstitle
    video_url: str | None  # video
    video_normalized_url: str | None  # video-normalized

    # Resources stored in filesystem
    bezel_path: str | None
    box2d_back_path: str | None
    box2d_side_path: str | None
    box3d_path: str | None
    fanart_path: str | None
    miximage_path: str | None
    miximage_v2_path: str | None
    physical_path: str | None
    marquee_path: str | None
    logo_path: str | None
    title_screen_path: str | None
    video_path: str | None
    video_normalized_path: str | None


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


def _get_rom_type(file: RomFile) -> str:
    if not file.is_top_level:
        return "dossier"
    if file.file_extension.lower() in _ISO_EXTENSIONS:
        return "iso"
    return "rom"


def extract_media_from_ss_game(rom: Rom, game: SSGame) -> SSMetadataMedia:
    preferred_media_types = get_preferred_media_types()

    ss_media = SSMetadataMedia(
        bezel_url=None,
        box2d_url=None,
        box2d_back_url=None,
        box2d_side_url=None,
        box3d_url=None,
        fanart_url=None,
        fullbox_url=None,
        logo_url=None,
        manual_url=None,
        marquee_url=None,
        miximage_url=None,
        miximage_v2_url=None,
        physical_url=None,
        screenshot_url=None,
        steamgrid_url=None,
        title_screen_url=None,
        video_url=None,
        video_normalized_url=None,
        bezel_path=None,
        box2d_back_path=None,
        box2d_side_path=None,
        box3d_path=None,
        fanart_path=None,
        miximage_path=None,
        miximage_v2_path=None,
        physical_path=None,
        marquee_path=None,
        logo_path=None,
        title_screen_path=None,
        video_path=None,
        video_normalized_path=None,
    )

    for region in get_preferred_regions(rom, for_media=True):
        for media in game.get("medias", []):
            if media.get("region", "unk") != region or media.get("parent") != "jeu":
                continue

            if media.get("type") == "box-2D-back" and not ss_media["box2d_back_url"]:
                ss_media["box2d_back_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.BOX2D_BACK in preferred_media_types:
                    ss_media["box2d_back_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.BOX2D_BACK)}/box2d_back.png"
                    )
            elif media.get("type") == "bezel-16-9" and not ss_media["bezel_url"]:
                ss_media["bezel_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.BEZEL in preferred_media_types:
                    ss_media["bezel_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.BEZEL)}/bezel.png"
                    )
            elif media.get("type") == "box-2D" and not ss_media["box2d_url"]:
                ss_media["box2d_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
            elif media.get("type") == "fanart" and not ss_media["fanart_url"]:
                ss_media["fanart_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.FANART in preferred_media_types:
                    ss_media["fanart_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.FANART)}/fanart.png"
                    )
            elif media.get("type") == "box-texture" and not ss_media["fullbox_url"]:
                ss_media["fullbox_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
            elif media.get("type") == "wheel-hd" and not ss_media["logo_url"]:
                ss_media["logo_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )

                if MetadataMediaType.LOGO in preferred_media_types:
                    ss_media["logo_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.LOGO)}/logo.png"
                    )
            elif media.get("type") == "wheel" and not ss_media["logo_url"]:
                ss_media["logo_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.LOGO in preferred_media_types:
                    ss_media["logo_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.LOGO)}/logo.png"
                    )
            elif media.get("type") == "manuel" and not ss_media["manual_url"]:
                ss_media["manual_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
            elif media.get("type") == "screenmarquee" and not ss_media["marquee_url"]:
                ss_media["marquee_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.MARQUEE in preferred_media_types:
                    ss_media["marquee_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.MARQUEE)}/marquee.png"
                    )
            elif (
                media.get("type") == "miximage1"
                or media.get("type") == "miximage2"
                or media.get("type") == "mixrbv1"
            ) and not ss_media["miximage_url"]:
                ss_media["miximage_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.MIXIMAGE in preferred_media_types:
                    ss_media["miximage_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.MIXIMAGE)}/miximage.png"
                    )
            elif media.get("type") == "mixrbv2" and not ss_media["miximage_v2_url"]:
                ss_media["miximage_v2_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.MIXIMAGE_V2 in preferred_media_types:
                    ss_media["miximage_v2_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.MIXIMAGE_V2)}/miximage_v2.png"
                    )
            elif media.get("type") == "support-2D" and not ss_media["physical_url"]:
                ss_media["physical_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.PHYSICAL in preferred_media_types:
                    ss_media["physical_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.PHYSICAL)}/physical.png"
                    )
            elif media.get("type") == "ss" and not ss_media["screenshot_url"]:
                ss_media["screenshot_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
            elif media.get("type") == "box-2D-side" and not ss_media["box2d_side_url"]:
                ss_media["box2d_side_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.BOX2D_SIDE in preferred_media_types:
                    ss_media["box2d_side_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.BOX2D_SIDE)}/box2d_side.png"
                    )
            elif media.get("type") == "steamgrid" and not ss_media["steamgrid_url"]:
                ss_media["steamgrid_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
            elif media.get("type") == "box-3D" and not ss_media["box3d_url"]:
                ss_media["box3d_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.BOX3D in preferred_media_types:
                    ss_media["box3d_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.BOX3D)}/box3d.png"
                    )
            elif media.get("type") == "sstitle" and not ss_media["title_screen_url"]:
                ss_media["title_screen_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.TITLE_SCREEN in preferred_media_types:
                    ss_media["title_screen_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.TITLE_SCREEN)}/title_screen.png"
                    )
            elif media.get("type") == "video" and not ss_media["video_url"]:
                ss_media["video_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.VIDEO in preferred_media_types:
                    ss_media["video_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.VIDEO)}/video.mp4"
                    )
            elif (
                media.get("type") == "video-normalized"
                and not ss_media["video_normalized_url"]
            ):
                ss_media["video_normalized_url"] = strip_sensitive_query_params(
                    media["url"], SENSITIVE_KEYS
                )
                if MetadataMediaType.VIDEO_NORMALIZED in preferred_media_types:
                    ss_media["video_normalized_path"] = (
                        f"{fs_resource_handler.get_media_resources_path(rom.platform_id, rom.id, MetadataMediaType.VIDEO_NORMALIZED)}/video-normalized.mp4"
                    )

    return ss_media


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
