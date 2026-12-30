"""Derive current download availability without altering publication history."""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata_catalog.editorial_namespace_revision import GLOBAL_PROJECTION_KEY
from handler.metadata_catalog.package import format_utc_timestamp
from models.metadata_catalog_publication import CatalogPublicationChange
from models.metadata_catalog_revision import CatalogEditorialNamespaceRevision


def publication_status_overrides(
    session: Session, namespace: str, jobs: list
) -> dict[str, str]:
    ready = [job for job in jobs if job.state == "ready_unsigned"]
    if not ready:
        return {}
    generation = _active_generation(session, namespace)
    revisions = dict(
        session.execute(
            select(
                CatalogEditorialNamespaceRevision.namespace,
                CatalogEditorialNamespaceRevision.revision,
            ).where(
                CatalogEditorialNamespaceRevision.namespace.in_(
                    (namespace, GLOBAL_PROJECTION_KEY)
                )
            )
        ).all()
    )
    expires = dict(
        session.execute(
            select(
                CatalogPublicationChange.publication_id,
                func.min(CatalogPublicationChange.valid_until),
            )
            .where(
                CatalogPublicationChange.publication_id.in_([job.id for job in ready])
            )
            .group_by(CatalogPublicationChange.publication_id)
        ).all()
    )
    now = format_utc_timestamp(datetime.now(UTC))
    result = {}
    for job in ready:
        if (
            generation is None
            or generation.id != job.generation_id
            or generation.community_projection_version != job.projection_version
            or revisions.get(namespace) != job.namespace_revision
            or revisions.get(GLOBAL_PROJECTION_KEY) != job.global_projection_revision
        ):
            result[job.id] = "publication_preview_changed"
        elif expires.get(job.id) is not None and expires[job.id] <= now:
            result[job.id] = "publication_evidence_expired"
    return result
