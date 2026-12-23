"""Conservative catalog linking for existing PC components."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models.metadata_catalog import (
    CatalogEntry,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogIdentifier,
    CatalogLinkState,
    CatalogLocalLink,
    CatalogRelease,
)
from models.rom import RomComponent

COMPONENT_IDENTIFIER_COLUMNS = {
    "igdb": "igdb_id",
    "moby": "moby_id",
    "steam": "steam_id",
    "launchbox": "launchbox_id",
}
COMPONENT_CATALOG_KINDS = {"dlc": {"dlc", "expansion"}}


def link_scanned_component_if_unique(
    session: Session, component_id: int, platform_slug: str
) -> CatalogLocalLink | None:
    """Link one existing component only on an exact, type-compatible identity."""
    component = session.scalar(
        select(RomComponent)
        .options(selectinload(RomComponent.component_metadata))
        .where(RomComponent.id == component_id)
    )
    metadata = component.component_metadata if component is not None else None
    allowed_kinds = (
        COMPONENT_CATALOG_KINDS.get(component.kind.value, set())
        if component is not None
        else set()
    )
    if metadata is None or not allowed_kinds:
        return None
    existing = session.scalar(
        select(CatalogLocalLink).where(CatalogLocalLink.component_id == component_id)
    )
    if existing is not None:
        return existing
    candidates: set[tuple[str, str]] = set()
    for identifier_namespace, attribute in COMPONENT_IDENTIFIER_COLUMNS.items():
        value = getattr(metadata, attribute, None)
        if value is None:
            continue
        rows = session.execute(
            select(CatalogRelease.namespace, CatalogEntry.catalog_id)
            .join(CatalogGeneration, CatalogEntry.generation_id == CatalogGeneration.id)
            .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
            .join(CatalogIdentifier, CatalogIdentifier.entry_id == CatalogEntry.id)
            .where(
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
                CatalogEntry.state == "active",
                CatalogEntry.kind.in_(allowed_kinds),
                CatalogIdentifier.namespace == identifier_namespace,
                CatalogIdentifier.value == str(value),
                CatalogIdentifier.platform_key == platform_slug,
            )
            .limit(2)
        )
        candidates.update(rows)
        if len(candidates) > 1:
            return None
    if len(candidates) != 1:
        return None
    namespace, catalog_id = candidates.pop()
    link = CatalogLocalLink(
        namespace=namespace,
        catalog_id=catalog_id,
        component_id=component_id,
        state=CatalogLinkState.ACCEPTED,
        source="catalog-scan",
    )
    session.add(link)
    session.flush()
    return link
