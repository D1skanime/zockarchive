"""Typed IGDB metadata contracts and stable rating lookup values."""

from typing import NotRequired, TypedDict

from .base_handler import BaseRom


class IGDBPlatform(TypedDict):
    slug: str
    igdb_id: int | None
    igdb_slug: NotRequired[str]
    name: NotRequired[str]
    category: NotRequired[str]
    generation: NotRequired[int]
    family_name: NotRequired[str]
    family_slug: NotRequired[str]
    url: NotRequired[str]
    url_logo: NotRequired[str]


class IGDBMetadataPlatform(TypedDict):
    igdb_id: int
    name: str


class IGDBAgeRating(TypedDict):
    rating: str
    category: str
    rating_cover_url: str


class IGDBRelatedGame(TypedDict):
    id: int
    name: str
    slug: str
    type: str
    cover_url: str
    steam_id: NotRequired[int]


class IGDBMetadataMultiplayerMode(TypedDict):
    campaigncoop: bool
    dropin: bool
    lancoop: bool
    offlinecoop: bool
    offlinecoopmax: int
    offlinemax: int
    onlinecoop: int
    onlinecoopmax: int
    onlinemax: int
    splitscreen: bool
    splitscreenonline: bool
    platform: IGDBMetadataPlatform


class IGDBMetadataFacet(TypedDict):
    id: str
    label: str
    source: str


class IGDBMetadataCompanyRole(TypedDict):
    id: int | None
    name: str
    roles: list[str]


class IGDBProviderMediaItem(TypedDict):
    id: str
    url: str


IGDBProviderMediaValue = str | IGDBProviderMediaItem


class IGDBProviderMedia(TypedDict):
    """Provider media accepts legacy URL snapshots and current native-ID entries.

    Older catalog rows retained IGDB image URLs before provider-native image IDs
    were persisted. Keep those snapshots readable so their URL-derived
    suppression identity remains stable until a later provider refresh replaces
    them with native-ID entries.
    """

    url_covers: list[IGDBProviderMediaValue]
    url_screenshots: list[IGDBProviderMediaValue]
    url_artworks: list[IGDBProviderMediaValue]


class IGDBMetadata(TypedDict):
    total_rating: str | None
    aggregated_rating: str | None
    first_release_date: int | None
    youtube_video_id: str | None
    genres: list[str]
    genre_ids: list[str]
    genre_options: list[IGDBMetadataFacet]
    franchises: list[str]
    alternative_names: list[str]
    collections: list[str]
    companies: list[str]
    main_developer: str | None
    publishers: list[str]
    themes: list[str]
    theme_ids: list[str]
    theme_options: list[IGDBMetadataFacet]
    company_roles: list[IGDBMetadataCompanyRole]
    pc_release_date: int | None
    game_modes: list[str]
    age_ratings: list[IGDBAgeRating]
    platforms: list[IGDBMetadataPlatform]
    multiplayer_modes: list[IGDBMetadataMultiplayerMode]
    player_count: str
    expansions: list[IGDBRelatedGame]
    dlcs: list[IGDBRelatedGame]
    remasters: list[IGDBRelatedGame]
    remakes: list[IGDBRelatedGame]
    expanded_games: list[IGDBRelatedGame]
    ports: list[IGDBRelatedGame]
    similar_games: list[IGDBRelatedGame]
    provider_media: NotRequired[IGDBProviderMedia]


class IGDBRom(BaseRom):
    igdb_id: int | None
    slug: NotRequired[str]
    steam_id: NotRequired[int]
    url_artworks: NotRequired[list[str]]
    igdb_metadata: NotRequired[IGDBMetadata]


IGDB_PLATFORM_CATEGORIES: dict[int, str] = {
    0: "Unknown",
    1: "Console",
    2: "Arcade",
    3: "Platform",
    4: "Operating System",
    5: "Portable Console",
    6: "Computer",
}
IGDB_AGE_RATING_ORGS: dict[int, str] = {
    0: "Unknown",
    1: "ESRB",
    2: "PEGI",
    3: "CERO",
    4: "USK",
    5: "GRAC",
    6: "CLASS_IND",
    7: "ACB",
}

_AGE_RATING_VALUES = (
    (1, "RP", 1, "esrb/esrb_rp"),
    (2, "EC", 1, "esrb/esrb_ec"),
    (3, "E", 1, "esrb/esrb_e"),
    (4, "E10+", 1, "esrb/esrb_e10"),
    (5, "T", 1, "esrb/esrb_t"),
    (6, "M", 1, "esrb/esrb_m"),
    (7, "AO", 1, "esrb/esrb_ao"),
    (8, "3", 2, "pegi/pegi_3"),
    (9, "7", 2, "pegi/pegi_7"),
    (10, "12", 2, "pegi/pegi_12"),
    (11, "16", 2, "pegi/pegi_16"),
    (12, "18", 2, "pegi/pegi_18"),
    (13, "A", 3, "cero/cero_a"),
    (14, "B", 3, "cero/cero_b"),
    (15, "C", 3, "cero/cero_c"),
    (16, "D", 3, "cero/cero_d"),
    (17, "Z", 3, "cero/cero_z"),
    (18, "0", 4, "usk/usk_0"),
    (19, "6", 4, "usk/usk_6"),
    (20, "12", 4, "usk/usk_12"),
    (21, "16", 4, "usk/usk_16"),
    (22, "18", 4, "usk/usk_18"),
    (23, "ALL", 5, "grac/grac_all"),
    (24, "12+", 5, "grac/grac_12"),
    (25, "15+", 5, "grac/grac_15"),
    (26, "19+", 5, "grac/grac_19"),
    (27, "TESTING", 5, "grac/grac_testing"),
    (28, "L", 6, "class_ind/class_ind_l"),
    (29, "10", 6, "class_ind/class_ind_10"),
    (30, "12", 6, "class_ind/class_ind_12"),
    (31, "14", 6, "class_ind/class_ind_14"),
    (32, "16", 6, "class_ind/class_ind_16"),
    (33, "18", 6, "class_ind/class_ind_18"),
    (34, "G", 7, "acb/acb_g"),
    (35, "PG", 7, "acb/acb_pg"),
    (36, "M", 7, "acb/acb_m"),
    (37, "MA 15+", 7, "acb/acb_ma15"),
    (38, "R 18+", 7, "acb/acb_r18"),
    (39, "RC", 7, "acb/acb_rc"),
)
IGDB_AGE_RATINGS: dict[int, IGDBAgeRating] = {
    identifier: {
        "rating": rating,
        "category": IGDB_AGE_RATING_ORGS[organization],
        "rating_cover_url": f"https://www.igdb.com/icons/rating_icons/{path}.png",
    }
    for identifier, rating, organization, path in _AGE_RATING_VALUES
}
