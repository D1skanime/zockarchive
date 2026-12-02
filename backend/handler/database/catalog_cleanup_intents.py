"""Cleanup-intent identity and claim values for catalog lifecycle work."""

from dataclasses import dataclass

from models.catalog_lifecycle import OwnedCleanupKind, RetainedCatalogIdentity


@dataclass(frozen=True, slots=True)
class ClaimedCleanupIntent:
    id: int
    version: int
    kind: str
    relative_path: str | None
    file_name: str | None


def cleanup_deduplication_key(
    retained: RetainedCatalogIdentity,
    kind: OwnedCleanupKind,
    *,
    resource_id: int | None = None,
) -> str:
    """Bind one cleanup request to the retained identity removal generation."""
    key = f"catalog:{retained.id}:generation:{retained.version}:{kind}"
    return f"{key}:{resource_id}" if resource_id is not None else key
