"""Cleanup-intent identity and claim values for catalog lifecycle work."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from models.assets import Screenshot
from models.catalog_lifecycle import (
    OwnedCleanupIntent,
    OwnedCleanupKind,
    RetainedCatalogIdentity,
)
from models.rom import Rom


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


def add_cleanup_intents(
    session: Session,
    rom: Rom,
    retained: RetainedCatalogIdentity,
    actor_user_id: int,
    screenshots: list[Screenshot],
    exact_cleanup_manifest: dict | None = None,
) -> int:
    intents = [
        OwnedCleanupIntent(
            retained_catalog_id=retained.id,
            kind=OwnedCleanupKind.RESOURCE,
            relative_path=rom.fs_resources_path,
            deduplication_key=cleanup_deduplication_key(
                retained, OwnedCleanupKind.RESOURCE
            ),
            actor_user_id=actor_user_id,
            exact_manifest=exact_cleanup_manifest,
            exact_progress=(
                {"cursor": 0, "retained": []}
                if exact_cleanup_manifest is not None
                else None
            ),
        )
    ]
    if exact_cleanup_manifest is not None:
        session.add_all(intents)
        session.flush()
        return len(intents)
    intents.extend(
        OwnedCleanupIntent(
            retained_catalog_id=retained.id,
            kind=OwnedCleanupKind.SCREENSHOT,
            resource_id=screenshot.id,
            relative_path=screenshot.file_path,
            file_name=screenshot.file_name,
            deduplication_key=cleanup_deduplication_key(
                retained,
                OwnedCleanupKind.SCREENSHOT,
                resource_id=screenshot.id,
            ),
            actor_user_id=actor_user_id,
        )
        for screenshot in screenshots
    )
    session.add_all(intents)
    session.flush()
    return len(intents)
