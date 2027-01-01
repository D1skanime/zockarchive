"""Library naming and owned asset classifications."""

from enum import Enum


class LibraryStructure(Enum):
    A = "struct_a"
    B = "struct_b"


LANGUAGES = (
    ("Ar", "Arabic"),
    ("Da", "Danish"),
    ("De", "German"),
    ("El", "Greek"),
    ("En", "English"),
    ("Es", "Spanish"),
    ("Fi", "Finnish"),
    ("Fr", "French"),
    ("It", "Italian"),
    ("Ja", "Japanese"),
    ("Ko", "Korean"),
    ("Nl", "Dutch"),
    ("No", "Norwegian"),
    ("Pl", "Polish"),
    ("Pt", "Portuguese"),
    ("Ru", "Russian"),
    ("Sr", "Serbian"),
    ("Sv", "Swedish"),
    ("Zh", "Chinese"),
    ("nolang", "No Language"),
)

REGIONS = (
    ("A", "Australia"),
    ("AS", "Asia"),
    ("B", "Brazil"),
    ("C", "Canada"),
    ("CH", "China"),
    ("E", "Europe"),
    ("F", "France"),
    ("FN", "Finland"),
    ("G", "Germany"),
    ("GR", "Greece"),
    ("H", "Holland"),
    ("HK", "Hong Kong"),
    ("I", "Italy"),
    ("J", "Japan"),
    ("K", "Korea"),
    ("NL", "Netherlands"),
    ("NO", "Norway"),
    ("PD", "Public Domain"),
    ("R", "Russia"),
    ("S", "Spain"),
    ("SW", "Sweden"),
    ("T", "Taiwan"),
    ("U", "USA"),
    ("UK", "England"),
    ("UNK", "Unknown"),
    ("UNL", "Unlicensed"),
    ("W", "World"),
)

REGIONS_BY_SHORTCODE = {region[0]: region[1] for region in REGIONS}
REGIONS_NAME_KEYS = frozenset(region[1].lower() for region in REGIONS)

# Maps full REGIONS names to lowercase shortcodes used by metadata providers
REGION_NAME_TO_PROVIDER_SHORTCODE: dict[str, str] = {
    "Australia": "au",
    "Asia": "asi",
    "Brazil": "br",
    "Canada": "ca",
    "China": "cn",
    "England": "uk",
    "Europe": "eu",
    "Finland": "fi",
    "France": "fr",
    "Germany": "de",
    "Greece": "gr",
    "Holland": "nl",
    "Hong Kong": "hk",
    "Italy": "it",
    "Japan": "jp",
    "Korea": "kr",
    "Netherlands": "nl",
    "Norway": "no",
    "Russia": "ru",
    "Spain": "sp",
    "Sweden": "se",
    "Taiwan": "tw",
    "USA": "us",
    "World": "wor",
}

_REGION_NAME_TO_PROVIDER_SHORTCODE_CI = {
    k.lower(): v for k, v in REGION_NAME_TO_PROVIDER_SHORTCODE.items()
}


def region_name_to_provider_shortcode(region_name: str | None) -> str | None:
    """Look up a provider shortcode for a region name (case-insensitive).

    ROM filename parsing can leave region names in their raw casing
    (e.g. "europe", "EUROPE"), so callers must normalize before lookup.
    """
    if not region_name:
        return None
    return _REGION_NAME_TO_PROVIDER_SHORTCODE_CI.get(region_name.lower())


LANGUAGES_BY_SHORTCODE = {lang[0]: lang[1] for lang in LANGUAGES}
LANGUAGES_NAME_KEYS = frozenset(lang[1].lower() for lang in LANGUAGES)


class CoverSize(Enum):
    SMALL = "small"
    BIG = "big"


class Asset(Enum):
    SAVES = "saves"
    STATES = "states"
    SCREENSHOTS = "screenshots"
