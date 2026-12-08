"""Direct contracts for role-safe provider media projection."""

from handler.metadata.provider_media_projection import (
    launchbox_provider_media,
    libretro_provider_media,
    provider_response_matches_id,
    screenscraper_provider_media,
)


def test_screenscraper_projects_only_its_explicit_game_media_roles() -> None:
    response = {
        "ss_id": 77,
        "ss_metadata": {
            "box2d_url": "https://media.example/cover.png",
            "screenshot_url": "https://media.example/screenshot.png",
            "fanart_url": "https://media.example/fanart.png",
            "logo_url": "https://media.example/wheel.png",
        },
    }

    assert screenscraper_provider_media(response) == {
        "url_covers": ["https://media.example/cover.png"],
        "url_screenshots": ["https://media.example/screenshot.png"],
        "url_artworks": ["https://media.example/fanart.png"],
        "url_logos": ["https://media.example/wheel.png"],
        "url_heroes": [],
    }


def test_launchbox_projects_banner_without_reclassifying_background_or_logo() -> None:
    response = {
        "launchbox_id": 12,
        "launchbox_metadata": {
            "images": [
                {"type": "Fanart - Background", "url": "https://media.example/bg.png"},
                {"type": "Clear Logo", "url": "https://media.example/logo.png"},
                {"type": "Banner", "url": "https://media.example/banner.png"},
                {"type": "Box - Front", "url": "https://media.example/box.png"},
            ]
        },
    }

    assert launchbox_provider_media(response) == {
        "url_covers": [{"type": "Box - Front", "url": "https://media.example/box.png"}],
        "url_screenshots": [],
        "url_artworks": [
            {"type": "Fanart - Background", "url": "https://media.example/bg.png"}
        ],
        "url_logos": [{"type": "Clear Logo", "url": "https://media.example/logo.png"}],
        "url_heroes": [{"type": "Banner", "url": "https://media.example/banner.png"}],
    }


def test_libretro_does_not_project_titles_or_logos_as_screenshots() -> None:
    response = {
        "libretro_id": "thumb-1",
        "url_cover": "https://media.example/box.png",
        "url_screenshots": ["https://media.example/snap.png"],
        "url_title_screens": ["https://media.example/title.png"],
        "url_logos": ["https://media.example/logo.png"],
    }

    assert libretro_provider_media(response) == {
        "url_covers": ["https://media.example/box.png"],
        "url_screenshots": ["https://media.example/snap.png"],
        "url_artworks": [],
        "url_logos": ["https://media.example/logo.png"],
        "url_heroes": [],
    }


def test_provider_response_identity_rejects_an_unconfirmed_payload() -> None:
    assert provider_response_matches_id({"igdb_id": 7}, "igdb_id", 7)
    assert not provider_response_matches_id({"igdb_id": None}, "igdb_id", 7)
    assert not provider_response_matches_id({"igdb_id": 8}, "igdb_id", 7)
