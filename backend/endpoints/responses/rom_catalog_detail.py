"""Catalog fields for one bounded ROM detail response."""

from __future__ import annotations

from typing import Any

from handler.metadata.metadata_locale import effective_catalog_locale
from models.rom import Rom

from .rom_catalog_resolution import (
    catalog_link_status_schema,
    catalog_resolution_schema,
)
from .rom_media import PcComponentSchema


def catalog_detail_fields(db_rom: Rom, metadata_locale: str | None) -> dict[str, Any]:
    """Attach independent read-only projections to a ROM and its components."""
    from handler.database import db_metadata_catalog_handler

    locale = effective_catalog_locale(metadata_locale)
    resolution = db_metadata_catalog_handler.resolve_rom_metadata(
        db_rom, requested_locale=locale
    )
    components = [
        PcComponentSchema.model_validate(component).model_copy(
            update={
                "catalog_resolution": catalog_resolution_schema(
                    db_metadata_catalog_handler.resolve_component_metadata(
                        component, requested_locale=locale
                    )
                ),
                "catalog_link": catalog_link_status_schema(
                    db_metadata_catalog_handler.get_component_link_status(component)
                ),
            }
        )
        for component in db_rom.components
    ]
    return {
        "catalog_resolution": catalog_resolution_schema(resolution),
        "catalog_link": catalog_link_status_schema(
            db_metadata_catalog_handler.get_rom_link_status(db_rom)
        ),
        "components": components,
    }
