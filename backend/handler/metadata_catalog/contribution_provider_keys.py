"""Provider references supported by private contribution field shapes."""

import json
import re

_PROVIDER = re.compile(r"^[a-z0-9][a-z0-9._-]{0,119}$")


def canonical_provider(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip().casefold()
    if not _PROVIDER.fullmatch(value):
        return None
    return "ss" if value == "screenscraper" else value


def contribution_providers(field: str, value: str, provenance: dict) -> set[str]:
    """Extract explicit provider identities without inferring from free text."""
    result: set[str] = set()
    provider = canonical_provider(provenance.get("provider"))
    if provider:
        result.add(provider)
    if field not in {"identifiers", "learning_evidence"}:
        return result
    try:
        data = json.loads(value)
    except (ValueError, TypeError):
        return result
    for item in data if isinstance(data, list) else [data]:
        if not isinstance(item, dict):
            continue
        identity = item if field == "identifiers" else item.get("provider")
        if isinstance(identity, dict):
            provider = canonical_provider(identity.get("namespace"))
            if provider:
                result.add(provider)
    return result
