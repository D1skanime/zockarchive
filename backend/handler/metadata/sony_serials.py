"""Platform-gated preparation for PS3 titles with Sony serial suffixes."""

import re
from typing import Final

# Keep the token grammar deliberately narrow. The boundary checks prevent a
# title word or a longer identifier from being mistaken for a Sony serial.
PS3_SONY_SERIAL_REGEX: Final = re.compile(
    r"(?<![A-Za-z0-9])(?P<serial>[A-Za-z]{4}-?\d{5})(?![A-Za-z0-9])"
)
_LEADING_SERIAL_DELIMITER: Final = re.compile(r"^[\s._-]+")
_TRAILING_SERIAL_DELIMITER: Final = re.compile(r"[\s._-]+$")
_OPENING_BRACKET: Final = re.compile(r"[\s._-]*[\[({][\s._-]*$")
_CLOSING_BRACKET: Final = re.compile(r"^[\s._-]*[\])}][\s._-]*")


def prepare_ps3_serial_title_term(
    search_term: str, *, platform_id: int, ps3_platform_id: int
) -> str:
    """Remove one recognized PS3 serial from a provider-only title term.

    Source names stay immutable. The caller supplies the already tag-stripped
    term and continues through its existing provider-specific normalizer.
    """
    if platform_id != ps3_platform_id:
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

    return " ".join(part for part in (before, after) if part).strip()
