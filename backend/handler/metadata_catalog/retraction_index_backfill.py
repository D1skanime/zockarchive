"""Progress one small evidence-index batch for known withdrawal generations."""

from sqlalchemy import exists, or_, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.evidence_index_build import process_evidence_index_batch
from handler.metadata_catalog.evidence_index_service import prepare_evidence_index
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)
from models.metadata_catalog_evidence_editorial import CatalogEvidenceIndexBuild


def progress_retraction_backfill() -> bool:
    """Start or resume at most one 100-row index batch, never a full rebuild."""
    with sync_session() as session:
        candidate = session.execute(
            select(CatalogRelease.namespace, CatalogGeneration.id)
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .outerjoin(
                CatalogEvidenceIndexBuild,
                CatalogEvidenceIndexBuild.generation_id == CatalogGeneration.id,
            )
            .where(
                CatalogGeneration.state.in_(
                    (CatalogGenerationState.ACTIVE, CatalogGenerationState.RETIRED)
                ),
                exists().where(
                    CatalogCommunityEvidence.generation_id == CatalogGeneration.id,
                    CatalogCommunityEvidence.state
                    == CatalogCommunityEvidenceState.TOMBSTONED,
                    CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
                ),
                or_(
                    CatalogEvidenceIndexBuild.generation_id.is_(None),
                    CatalogEvidenceIndexBuild.state.in_(
                        ("queued", "running", "paused")
                    ),
                ),
            )
            .order_by(CatalogGeneration.id)
            .limit(1)
        ).first()
    if candidate is None:
        return False
    generation_id, state = prepare_evidence_index(candidate.namespace, candidate.id)
    if state != "ready":
        try:
            process_evidence_index_batch(generation_id)
        except Exception:
            with sync_session.begin() as session:
                build = session.get(
                    CatalogEvidenceIndexBuild, generation_id, with_for_update=True
                )
                if build is not None and build.state != "ready":
                    build.state = "failed"
            raise
    return True
