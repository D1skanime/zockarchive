"""Translate portable catalog provider names to scan-provider keys."""

from __future__ import annotations

# Catalogs retain these external spellings as provenance. Scan code only speaks
# the internal keys on the right, so unlisted providers cannot create dead data.
CATALOG_TO_SEARCH_PROVIDER_NAMESPACE = {
    "igdb": "igdb",
    "launchbox": "launchbox",
    "moby": "moby",
    "ss": "ss",
    "screenscraper": "ss",
}
SEARCH_PROVIDER_NAMESPACES = tuple(
    sorted(set(CATALOG_TO_SEARCH_PROVIDER_NAMESPACE.values()))
)


def normalize_catalog_provider_namespace(namespace: str) -> str:
    """Return the internal provider key or reject an unusable catalog reference."""
    try:
        return CATALOG_TO_SEARCH_PROVIDER_NAMESPACE[namespace]
    except KeyError as error:
        raise ValueError("unsupported catalog learning provider namespace") from error


def catalog_provider_namespaces_for_search(namespace: str) -> tuple[str, ...]:
    """Return stored provenance spellings consumed by one scan provider."""
    if namespace not in SEARCH_PROVIDER_NAMESPACES:
        raise ValueError("unsupported scan provider namespace")
    return tuple(
        external
        for external, internal in CATALOG_TO_SEARCH_PROVIDER_NAMESPACE.items()
        if internal == namespace
    )
