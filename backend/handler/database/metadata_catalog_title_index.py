"""Protected access to the resumable catalog title index state."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.metadata_catalog import (
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)
from models.metadata_catalog_search_index import CatalogTitleIndexBuild


class MetadataCatalogTitleIndex:
    """Bind preparation and status to one active namespace generation."""

    @begin_session
    def get_title_index_state(self, namespace: str, *, session: Session = None) -> dict:  # type: ignore
        generation = session.scalar(
            select(CatalogGeneration)
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .where(
                CatalogRelease.namespace == namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            )
        )
        if generation is None:
            return {
                "generation_id": None,
                "state": "unavailable",
                "processed": 0,
                "updated_at": None,
            }
        build = session.get(CatalogTitleIndexBuild, generation.id)
        return {
            "generation_id": generation.id,
            "state": build.state if build else "unavailable",
            "processed": build.processed if build else 0,
            "updated_at": build.updated_at if build else None,
        }

    @begin_session
    def prepare_title_index(self, namespace: str, *, session: Session = None) -> tuple[int, str]:  # type: ignore
        generation = session.scalar(
            select(CatalogGeneration)
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .where(
                CatalogRelease.namespace == namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            )
            .with_for_update()
        )
        if generation is None:
            raise LookupError("catalog_generation_not_found")
        build = session.get(CatalogTitleIndexBuild, generation.id)
        if build is None:
            build = CatalogTitleIndexBuild(
                generation_id=generation.id,
                state="queued",
                cursor=0,
                gram_offset=0,
                processed=0,
            )
            session.add(build)
        elif build.state in {"failed", "paused"}:
            build.state = "queued"
        session.flush()
        return generation.id, build.state

    @begin_session
    def fail_title_index_enqueue(self, generation_id: int, *, session: Session = None) -> None:  # type: ignore
        build = session.get(CatalogTitleIndexBuild, generation_id, with_for_update=True)
        if build is not None and build.state == "queued":
            build.state = "failed"
