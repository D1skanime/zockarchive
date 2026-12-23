"""Bounded catalog provenance DTOs for the ROM-detail response."""

from __future__ import annotations

from handler.metadata_catalog.rom_resolution import (
    CatalogRomLinkStatus,
    CatalogRomResolution,
)

from .base import BaseModel


class CatalogDescriptionResolutionSchema(BaseModel):
    """Read-only description projection with source and locale provenance."""

    text: str | None
    source: str
    requested_locale: str
    resolved_locale: str | None
    catalog_revision: int | None


class CatalogMetadataResolutionSchema(BaseModel):
    """Effective values without exposing package or provider payloads."""

    title: str | None
    title_source: str
    description: CatalogDescriptionResolutionSchema
    localized_descriptions: dict[str, str]
    namespace: str | None
    catalog_id: str | None


class CatalogLinkStatusSchema(BaseModel):
    """A local catalog-link decision that remains visible after rejection."""

    namespace: str
    catalog_id: str
    state: str
    source: str


def catalog_resolution_schema(
    resolution: CatalogRomResolution,
) -> CatalogMetadataResolutionSchema:
    """Map the read-only handler result to the public bounded response DTO."""
    return CatalogMetadataResolutionSchema(
        title=resolution.title if isinstance(resolution.title, str) else None,
        title_source=resolution.title_source,
        description=CatalogDescriptionResolutionSchema(
            text=resolution.description.text,
            source=resolution.description.source,
            requested_locale=resolution.description.requested_locale,
            resolved_locale=resolution.description.resolved_locale,
            catalog_revision=resolution.description.catalog_revision,
        ),
        localized_descriptions=resolution.catalog_descriptions,
        namespace=resolution.namespace,
        catalog_id=resolution.catalog_id,
    )


def catalog_link_status_schema(
    status: CatalogRomLinkStatus | None,
) -> CatalogLinkStatusSchema | None:
    """Keep a rejected or inactive local decision inspectable in the UI."""
    if status is None:
        return None
    return CatalogLinkStatusSchema(
        namespace=status.namespace,
        catalog_id=status.catalog_id,
        state=status.state.value,
        source=status.source,
    )
