from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

from adapters.services.screenscraper_types import SSGame
from config.config_manager import MetadataMediaType
from handler.filesystem import fs_resource_handler
from models.rom import Rom, RomFile

from .base_handler import strip_sensitive_query_params
from .ss_scan_state import (
    _ISO_EXTENSIONS,
    SENSITIVE_KEYS,
    get_preferred_media_types,
    get_preferred_regions,
)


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


if TYPE_CHECKING:
    from .ss_metadata_mapping import (
        SSAgeRating,
        SSMetadata,
        SSRom,
        build_ss_game,
        extract_metadata_from_ss_rom,
    )


def __getattr__(name: str):
    """Resolve legacy mapping exports only after media extraction is loaded."""
    if name in {
        "SSAgeRating",
        "SSMetadata",
        "SSRom",
        "build_ss_game",
        "extract_metadata_from_ss_rom",
    }:
        from . import ss_metadata_mapping

        return getattr(ss_metadata_mapping, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "SSAgeRating",
    "SSMetadata",
    "SSMetadataMedia",
    "SSRom",
    "build_ss_game",
    "extract_media_from_ss_game",
    "extract_metadata_from_ss_rom",
]
