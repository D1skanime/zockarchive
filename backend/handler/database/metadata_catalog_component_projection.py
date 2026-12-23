"""Read-only component catalog projection methods for the catalog handler."""

from __future__ import annotations

from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.metadata_catalog.rom_resolution import (
    CatalogRomLinkStatus,
    CatalogRomResolution,
    get_component_link_status,
    resolve_component_metadata,
)
from models.rom import RomComponent


class MetadataCatalogComponentProjection:
    """Expose component catalog reads without coupling them to parent ROM links."""

    @begin_session
    def resolve_component_metadata(
        self,
        component: RomComponent,
        *,
        requested_locale: str,
        session: Session = None,
    ) -> CatalogRomResolution:  # type: ignore
        return resolve_component_metadata(
            session, component, requested_locale=requested_locale
        )

    @begin_session
    def get_component_link_status(
        self, component: RomComponent, *, session: Session = None
    ) -> CatalogRomLinkStatus | None:  # type: ignore
        return get_component_link_status(session, component)
