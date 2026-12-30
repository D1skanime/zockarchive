"""Portable normalization and binary keys for catalog title search."""

import unicodedata


def normalize_title(value: str) -> str:
    """Use the same Unicode normalization for titles and query terms."""
    return unicodedata.normalize("NFKC", value).casefold()


def title_grams(value: str) -> list[bytes]:
    """Return deterministic keys, including one- and two-character terms."""
    return sorted(
        {
            value[position : position + width].encode("utf-8")
            for width in (1, 2, 3)
            for position in range(max(0, len(value) - width + 1))
        }
    )
