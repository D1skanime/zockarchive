"""Platform-gated preparation for PS3 titles with Sony serial suffixes."""

import re
from typing import Final

# Official PS3 disc and PSN serial prefixes. The provider-only title cleanup
# must not treat arbitrary four-letter title tokens as Sony identifiers.
PS3_SONY_SERIAL_PREFIXES: Final = (
    "BCAS",
    "BCES",
    "BCJS",
    "BCKS",
    "BCUS",
    "BLAS",
    "BLES",
    "BLJM",
    "BLJS",
    "BLKS",
    "BLUS",
    "NPEA",
    "NPEB",
    "NPHA",
    "NPHB",
    "NPJA",
    "NPJB",
    "NPJG",
    "NPJJ",
    "NPJU",
    "NPUB",
    "NPUA",
    "NPUH",
)

PS3_PROVIDER_PLATFORM_IDS: Final = {
    "igdb": 9,
    "moby": 81,
    "screenscraper": 59,
}

# Boundary checks prevent a title word or longer identifier from being mistaken
# for a serial. Official prefixes accept compact and hyphenated five-digit IDs.
PS3_SONY_SERIAL_REGEX: Final = re.compile(
    rf"(?<![A-Za-z0-9])(?P<serial>(?:{'|'.join(PS3_SONY_SERIAL_PREFIXES)})-?\d{{5}})(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_LEADING_SERIAL_DELIMITER: Final = re.compile(r"^[\s._-]+")
_TRAILING_SERIAL_DELIMITER: Final = re.compile(r"[\s._-]+$")
_OPENING_BRACKET: Final = re.compile(r"[\s._-]*[\[({][\s._-]*$")
_CLOSING_BRACKET: Final = re.compile(r"^[\s._-]*[\])}][\s._-]*")


def extract_ps3_serial(value: str) -> str | None:
    """Return one canonical PS3 Title-ID only when its prefix is recognised.

    Callers retain the surrounding source evidence. This helper deliberately
    normalizes syntax only, it does not infer a release, region, or catalog
    identity from the serial.
    """
    match = PS3_SONY_SERIAL_REGEX.search(value)
    if match is None:
        return None
    return match.group("serial").replace("-", "").upper()


def get_ps3_screenscraper_serial_candidate(
    platform_id: int,
    ps3_title_id: str | None,
    ps3_title_id_conflict: bool,
    file_name: str,
) -> str | None:
    """Return exact PS3 release evidence only when it can safely reach ScreenScraper.

    Conflicting Title-ID evidence cannot authorize a provider release lookup.
    """
    if platform_id != PS3_PROVIDER_PLATFORM_IDS["screenscraper"]:
        return None
    if ps3_title_id_conflict:
        return None
    return ps3_title_id if ps3_title_id is not None else extract_ps3_serial(file_name)


def prepare_ps3_serial_title_term(
    search_term: str, provider: str, platform_id: int
) -> str:
    """Remove one recognized PS3 serial from a provider-only title term.

    Source names stay immutable. The caller supplies the already tag-stripped
    term and continues through its existing provider-specific normalizer.
    """
    if platform_id != PS3_PROVIDER_PLATFORM_IDS.get(provider):
        return search_term

    match = PS3_SONY_SERIAL_REGEX.search(search_term)
    if match is None:
        return search_term

    before = search_term[: match.start()]
    after = search_term[match.end() :]
    before = _OPENING_BRACKET.sub("", before)
    after = _CLOSING_BRACKET.sub("", after)
    before = _TRAILING_SERIAL_DELIMITER.sub("", before)
    after = _LEADING_SERIAL_DELIMITER.sub("", after)

    prepared_term = " ".join(part for part in (before, after) if part).strip()
    return prepared_term or search_term
