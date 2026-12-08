"""Provider-specific media roles projected into the shared owned-media inventory."""

from collections.abc import Mapping
from typing import Any


def provider_response_matches_id(
    response: object, identifier: str, expected_id: int | str | None
) -> bool:
    """Require a provider response to confirm the ROM identity before replacing it."""
    if expected_id is None:
        return False
    actual_id = _response_value(response, identifier)
    return actual_id == expected_id


def screenscraper_provider_media(response: object) -> dict[str, object]:
    """Project ScreenScraper's game-level image roles without mixing origins."""
    metadata = _response_value(response, "ss_metadata")
    if not isinstance(metadata, Mapping):
        return _empty_media()
    return {
        "url_covers": _urls(metadata.get("box2d_url")),
        "url_screenshots": _urls(metadata.get("screenshot_url")),
        "url_artworks": _urls(metadata.get("fanart_url")),
        "url_logos": _urls(metadata.get("logo_url")),
        "url_heroes": [],
    }


def launchbox_provider_media(response: object) -> dict[str, object]:
    """Project only LaunchBox game artwork roles supported by its image catalog."""
    metadata = _response_value(response, "launchbox_metadata")
    if not isinstance(metadata, Mapping):
        return _empty_media()
    images = metadata.get("images")
    if not isinstance(images, list):
        return _empty_media()
    covers: list[dict[str, Any]] = []
    screenshots: list[dict[str, Any]] = []
    artworks: list[dict[str, Any]] = []
    logos: list[dict[str, Any]] = []
    heroes: list[dict[str, Any]] = []
    for image in images:
        if not isinstance(image, Mapping):
            continue
        image_type, url = image.get("type"), image.get("url")
        if not isinstance(url, str) or not url:
            continue
        candidate = dict(image)
        if image_type in {
            "Box - Front",
            "Box - Front - Reconstructed",
            "Fanart - Box - Front",
            "Box - 3D",
            "Amazon Poster",
            "Epic Games Poster",
            "GOG Poster",
            "Steam Poster",
        }:
            covers.append(candidate)
        elif isinstance(image_type, str) and "Screenshot" in image_type:
            screenshots.append(candidate)
        elif image_type == "Fanart - Background":
            artworks.append(candidate)
        elif image_type == "Clear Logo":
            logos.append(candidate)
        elif image_type == "Banner":
            heroes.append(candidate)
    return {
        "url_covers": covers,
        "url_screenshots": screenshots,
        "url_artworks": artworks,
        "url_logos": logos,
        "url_heroes": heroes,
    }


def libretro_provider_media(response: object) -> dict[str, object]:
    """Keep Libretro logos out of screenshot and background roles."""
    return {
        "url_covers": _urls(_response_value(response, "url_cover")),
        "url_screenshots": _url_list(_response_value(response, "url_screenshots")),
        "url_artworks": [],
        "url_logos": _url_list(_response_value(response, "url_logos")),
        "url_heroes": [],
    }


def _response_value(response: object, key: str) -> object:
    if isinstance(response, Mapping):
        return response.get(key)
    return getattr(response, key, None)


def _urls(value: object) -> list[str]:
    return [value] if isinstance(value, str) and value else []


def _url_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str) and item]


def _empty_media() -> dict[str, object]:
    return {
        "url_covers": [],
        "url_screenshots": [],
        "url_artworks": [],
        "url_logos": [],
        "url_heroes": [],
    }
