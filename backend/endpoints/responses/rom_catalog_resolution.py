"""Bounded catalog provenance DTOs for the ROM-detail response."""

from __future__ import annotations

from handler.metadata_catalog.rom_resolution import CatalogRomResolution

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
    namespace: str | None
    catalog_id: str | None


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
        namespace=resolution.namespace,
        catalog_id=resolution.catalog_id,
    )
