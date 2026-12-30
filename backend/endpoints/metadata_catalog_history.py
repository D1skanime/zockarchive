"""Protected, keyset-paged history of stored catalog packages and switches."""

from typing import Literal

from fastapi import HTTPException, Request
from sqlalchemy import select

from decorators.auth import protected_route
from endpoints.responses.metadata_catalog_history import (
    CatalogGenerationEventItem,
    CatalogGenerationEventPage,
    CatalogPackageHistoryItem,
    CatalogPackageHistoryPage,
)
from handler.auth.constants import Scope
from handler.database.base_handler import sync_session
from models.metadata_catalog import CatalogGeneration, CatalogRelease, CatalogTrustLevel
from models.metadata_catalog_history import CatalogGenerationEvent
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog", tags=["metadata-catalog"])


@protected_route(router.get, "/package-history", [Scope.USERS_READ])
def package_history(
    request: Request,
    namespace: str | None = None,
    release_prefix: str | None = None,
    package_type: Literal["snapshot", "delta"] | None = None,
    before_id: int | None = None,
    limit: int = 50,
) -> CatalogPackageHistoryPage:
    if (
        not 1 <= limit <= 100
        or (before_id is not None and before_id < 1)
        or (namespace is not None and not 1 <= len(namespace) <= 120)
        or (release_prefix is not None and not 1 <= len(release_prefix) <= 120)
    ):
        raise HTTPException(status_code=422, detail="invalid package history filters")
    with sync_session() as session:
        query = select(CatalogGeneration, CatalogRelease).join(
            CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id
        )
        if namespace is not None:
            query = query.where(CatalogRelease.namespace == namespace)
        if release_prefix is not None:
            query = query.where(
                CatalogRelease.release_id.startswith(release_prefix, autoescape=True)
            )
        if package_type is not None:
            query = query.where(CatalogRelease.is_delta.is_(package_type == "delta"))
        if before_id is not None:
            query = query.where(CatalogGeneration.id < before_id)
        rows = session.execute(
            query.order_by(CatalogGeneration.id.desc()).limit(limit + 1)
        ).all()
        more = len(rows) > limit
        rows = rows[:limit]
        return CatalogPackageHistoryPage(
            items=[
                CatalogPackageHistoryItem(
                    generation_id=generation.id,
                    namespace=release.namespace,
                    release_id=release.release_id,
                    release_sequence=release.release_sequence,
                    package_type="delta" if release.is_delta else "snapshot",
                    state=generation.state.value,
                    created_at=release.created_at,
                    publisher=None,
                    signature_status=(
                        "verified"
                        if release.trust_level is CatalogTrustLevel.OFFICIAL
                        else "unknown"
                    ),
                    manifest_digest=generation.manifest_digest,
                    base_manifest_digest=generation.base_manifest_digest,
                    entry_count=generation.entry_count,
                )
                for generation, release in rows
            ],
            next_before_id=rows[-1][0].id if more else None,
        )


@protected_route(
    router.get, "/package-history/{generation_id}/events", [Scope.USERS_READ]
)
def generation_events(
    request: Request, generation_id: int, before_id: int | None = None, limit: int = 50
) -> CatalogGenerationEventPage:
    if not 1 <= limit <= 100 or (before_id is not None and before_id < 1):
        raise HTTPException(status_code=422, detail="invalid history pagination")
    with sync_session() as session:
        if session.get(CatalogGeneration, generation_id) is None:
            raise HTTPException(status_code=404, detail="catalog generation not found")
        query = select(CatalogGenerationEvent).where(
            CatalogGenerationEvent.generation_id == generation_id
        )
        if before_id is not None:
            query = query.where(CatalogGenerationEvent.id < before_id)
        rows = list(
            session.scalars(
                query.order_by(CatalogGenerationEvent.id.desc()).limit(limit + 1)
            )
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return CatalogGenerationEventPage(
            items=[
                CatalogGenerationEventItem(
                    id=row.id,
                    generation_id=row.generation_id,
                    previous_generation_id=row.previous_generation_id,
                    actor_id=row.actor_id,
                    action=row.action,
                    created_at=row.created_at,
                )
                for row in rows
            ],
            next_before_id=rows[-1].id if more else None,
        )
