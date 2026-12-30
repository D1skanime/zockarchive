"""Serialize release-name use while preserving stale preparation history."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata_catalog.editorial_selection_guard import EditorialSelectionChanged
from models.metadata_catalog import CatalogRelease
from models.metadata_catalog_publication import CatalogPublication


def check_release_available(
    session: Session,
    *,
    namespace: str,
    release_id: str,
    generation_id: int,
    projection_version: int,
    global_projection_revision: int,
    namespace_revision: int,
    current_id: str | None = None
) -> None:
    """Caller must hold the active generation and namespace-revision locks."""
    if session.scalar(
        select(CatalogRelease.id).where(
            CatalogRelease.namespace == namespace,
            CatalogRelease.release_id == release_id,
        )
    ):
        raise EditorialSelectionChanged("publication_release_exists")
    query = select(CatalogPublication).where(
        CatalogPublication.namespace == namespace,
        CatalogPublication.release_id == release_id,
        CatalogPublication.state.in_(
            ("queued", "validating", "running", "ready_unsigned")
        ),
    )
    if current_id is not None:
        query = query.where(CatalogPublication.id != current_id)
    for other in session.scalars(query):
        if other.state == "ready_unsigned" and (
            other.generation_id != generation_id
            or other.projection_version != projection_version
            or other.global_projection_revision != global_projection_revision
            or other.namespace_revision != namespace_revision
        ):
            continue
        else:
            raise EditorialSelectionChanged("publication_release_exists")
