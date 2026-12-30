"""Protected generation and build lifecycle for the evidence editor."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from models.metadata_catalog import (
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)
from models.metadata_catalog_evidence_editorial import CatalogEvidenceIndexBuild


def evidence_generation(
    session, namespace: str, generation_id: int | None, *, lock: bool = False
):
    statement = (
        select(CatalogGeneration)
        .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
        .where(CatalogRelease.namespace == namespace)
    )
    if generation_id is None:
        statement = statement.where(
            CatalogGeneration.state == CatalogGenerationState.ACTIVE
        )
    else:
        statement = statement.where(
            CatalogGeneration.id == generation_id,
            CatalogGeneration.state.in_(
                (CatalogGenerationState.ACTIVE, CatalogGenerationState.RETIRED)
            ),
        )
    if lock:
        statement = statement.with_for_update(of=CatalogGeneration)
    generation = session.scalar(statement)
    if generation is None:
        raise LookupError("catalog_generation_not_found")
    return generation


def evidence_index_status(namespace: str, generation_id: int | None) -> dict:
    with sync_session() as session:
        generation = evidence_generation(session, namespace, generation_id)
        build = session.get(CatalogEvidenceIndexBuild, generation.id)
        return {
            "generation_id": generation.id,
            "state": build.state if build else "unavailable",
            "processed": build.processed if build else 0,
            "updated_at": build.updated_at if build else None,
        }


def prepare_evidence_index(
    namespace: str, generation_id: int | None
) -> tuple[int, str]:
    with sync_session.begin() as session:
        generation = evidence_generation(session, namespace, generation_id, lock=True)
        build = session.get(
            CatalogEvidenceIndexBuild, generation.id, with_for_update=True
        )
        if build is None:
            build = CatalogEvidenceIndexBuild(
                generation_id=generation.id, state="queued", cursor_id=0, processed=0
            )
            session.add(build)
        elif build.state in {"failed", "paused"}:
            build.state = "queued"
        session.flush()
        return generation.id, build.state


def fail_evidence_index_enqueue(generation_id: int) -> None:
    with sync_session.begin() as session:
        build = session.get(
            CatalogEvidenceIndexBuild, generation_id, with_for_update=True
        )
        if build is not None and build.state == "queued":
            build.state = "failed"
