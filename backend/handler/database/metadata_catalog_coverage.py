"""Protected, generation-scoped editorial coverage access."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.metadata_catalog import (
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)
from models.metadata_catalog_coverage import (
    CatalogCoverageBuild,
    CatalogCoveragePlatform,
)


class MetadataCatalogCoverage:
    """Expose completed projections without calculating counts in request handlers."""

    @begin_session
    def get_catalog_coverage(self, namespace: str, after_id: int, limit: int, expected_generation: int | None, *, session: Session = None) -> dict:  # type: ignore
        generation = session.scalar(
            select(CatalogGeneration)
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .where(
                CatalogRelease.namespace == namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            )
        )
        if generation is None:
            if expected_generation is not None:
                raise ValueError("catalog_generation_changed")
            return {
                "generation_id": None,
                "state": "unavailable",
                "processed": 0,
                "updated_at": None,
                "items": [],
                "next_after_id": None,
            }
        if expected_generation is not None and generation.id != expected_generation:
            raise ValueError("catalog_generation_changed")
        build = session.get(CatalogCoverageBuild, generation.id)
        if build is None or build.state != "ready":
            return {
                "generation_id": generation.id,
                "state": build.state if build else "unavailable",
                "processed": build.processed if build else 0,
                "updated_at": build.updated_at if build else None,
                "items": [],
                "next_after_id": None,
            }
        rows = list(
            session.scalars(
                select(CatalogCoveragePlatform)
                .where(
                    CatalogCoveragePlatform.generation_id == generation.id,
                    CatalogCoveragePlatform.id > after_id,
                )
                .order_by(CatalogCoveragePlatform.id)
                .limit(limit + 1)
            )
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "generation_id": generation.id,
            "state": "ready",
            "processed": build.processed,
            "updated_at": build.updated_at,
            "items": [
                {
                    "platform": None if row.platform_missing else row.platform_key,
                    "total": row.total,
                    "descriptions": row.descriptions,
                }
                for row in rows
            ],
            "next_after_id": rows[-1].id if more else None,
        }

    @begin_session
    def prepare_catalog_coverage(self, namespace: str, *, session: Session = None) -> tuple[int, str]:  # type: ignore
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
        build = session.get(CatalogCoverageBuild, generation.id)
        if build is None:
            build = CatalogCoverageBuild(
                generation_id=generation.id, state="queued", cursor=0, processed=0
            )
            session.add(build)
        elif build.state in {"failed", "paused"}:
            build.state = "queued"
        session.flush()
        return generation.id, build.state

    @begin_session
    def fail_catalog_coverage_enqueue(self, generation_id: int, *, session: Session = None) -> None:  # type: ignore
        build = session.get(CatalogCoverageBuild, generation_id, with_for_update=True)
        if build is not None and build.state == "queued":
            build.state = "failed"
