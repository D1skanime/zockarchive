"""Bounded conflict-key validation through the conflict overview contract."""

import re

from handler.metadata_catalog.editorial_selection_pages import conflict_page

_IDENTITY = re.compile(r"^[0-9a-f]{64}$")


def parse_conflict_keys(keys: list[int | str]) -> dict[str, list]:
    if not keys or len(keys) > 100 or len(set(keys)) != len(keys):
        raise ValueError("invalid_selection_items")
    parsed: dict[str, list[int | str]] = {
        "evidence": [],
        "identity": [],
        "contribution": [],
    }
    for key in keys:
        if not isinstance(key, str) or ":" not in key or len(key) > 80:
            raise ValueError("invalid_selection_items")
        source, value = key.split(":", 1)
        if source == "identity" and _IDENTITY.fullmatch(value):
            parsed[source].append(value)
        elif (
            source in {"evidence", "contribution"}
            and value.isascii()
            and value.isdecimal()
            and 0 < int(value) <= 2147483647
            and str(int(value)) == value
        ):
            parsed[source].append(int(value))
        else:
            raise ValueError("invalid_selection_items")
    return parsed


def matching_conflict_rows(
    session, selection, keys: list[int | str]
) -> list[tuple[str, int]]:
    parsed = parse_conflict_keys(keys)
    result = conflict_page(session, selection, None, parsed)
    return [
        (f"{item['source']}:{item['id']}", item["revision"]) for item in result["items"]
    ]
