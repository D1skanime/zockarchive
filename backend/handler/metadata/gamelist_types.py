"""Typed gamelist records and ES-DE media field mappings."""

from typing import Final, NotRequired, TypedDict

from .base_handler import BaseRom


class GamelistMetadataMedia(TypedDict):
    box2d_url: str | None
    box2d_back_url: str | None
    box3d_url: str | None
    fanart_url: str | None
    image_url: str | None
    manual_url: str | None
    marquee_url: str | None
    miximage_url: str | None
    miximage_v2_url: str | None
    physical_url: str | None
    screenshot_url: str | None
    thumbnail_url: str | None
    title_screen_url: str | None
    video_url: str | None


class GamelistMetadata(GamelistMetadataMedia):
    rating: float | None
    first_release_date: str | None
    sort_name: str | None
    companies: list[str] | None
    franchises: list[str] | None
    genres: list[str] | None
    player_count: str | None
    md5_hash: str | None
    box3d_path: str | None
    miximage_path: str | None
    miximage_v2_path: str | None
    physical_path: str | None
    marquee_path: str | None
    video_path: str | None


class GamelistRom(BaseRom):
    gamelist_id: str | None
    regions: NotRequired[list[str]]
    languages: NotRequired[list[str]]
    gamelist_metadata: NotRequired[GamelistMetadata]


ESDE_MEDIA_MAP: Final = {
    "image_url": "images",
    "box2d_url": "covers",
    "box2d_back_url": "backcovers",
    "box3d_url": "3dboxes",
    "fanart_url": "fanart",
    "manual_url": "manuals",
    "marquee_url": "marquees",
    "miximage_url": "miximages",
    "miximage_v2_url": "miximages_v2",
    "physical_url": "physicalmedia",
    "screenshot_url": "screenshots",
    "title_screen_url": "titlescreens",
    "thumbnail_url": "thumbnails",
    "video_url": "videos",
}

XML_TAG_MAP: Final = {
    "image_url": "image",
    "box2d_url": "cover",
    "box2d_back_url": "backcover",
    "box3d_url": "box3d",
    "fanart_url": "fanart",
    "manual_url": "manual",
    "marquee_url": "marquee",
    "miximage_url": "miximage",
    "miximage_v2_url": "miximage_v2",
    "physical_url": "physicalmedia",
    "screenshot_url": "screenshot",
    "title_screen_url": "title_screen",
    "thumbnail_url": "thumbnail",
    "video_url": "video",
}
