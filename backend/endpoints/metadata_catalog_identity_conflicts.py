"""Protected individual review of catalog identity conflict candidates."""

import re
from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException, Request

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.responses.metadata_catalog import (
    CatalogIdentityConflictDecisionPage,
    CatalogIdentityConflictDetail,
    CatalogIdentityConflictItem,
    CatalogIdentityConflictPage,
    CatalogIdentityConflictReview,
    CatalogTitleIndexResponse,
)
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.metadata_catalog.identity_conflict_projection import (
    build_identity_conflicts,
)
from handler.redis_handler import low_prio_queue
from utils.router import APIRouter

router = APIRouter(
    prefix="/metadata-catalog/curation/identity-conflicts", tags=["metadata-catalog"]
)
_KEY = re.compile(r"^[0-9a-f]{64}$")


def _namespace(value: str) -> None:
    if not value or len(value) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")


def _schedule_identity_conflicts(namespace: str) -> None:
    generation_id, state = db_metadata_catalog_handler.prepare_identity_conflict_index(
        namespace
    )
    if state == "ready":
        return
    try:
        job_id = f"za-catalog-identity-conflicts-{generation_id}"
        job = low_prio_queue.fetch_job(job_id)
        status = job.get_status() if job is not None else None
        if job is not None and getattr(status, "value", status) in {
            "finished",
            "failed",
            "stopped",
            "canceled",
        }:
            job.delete()
            job = None
        if job is None:
            low_prio_queue.enqueue_call(
                build_identity_conflicts,
                args=(generation_id,),
                timeout=3600,
                job_id=job_id,
                unique=True,
            )
    except Exception:
        db_metadata_catalog_handler.fail_identity_conflict_enqueue(generation_id)
        raise


@protected_route(router.get, "/index", [Scope.USERS_READ])
def identity_conflict_index_status(
    request: Request, namespace: str
) -> CatalogTitleIndexResponse:
    _require_curation_enabled(request)
    _namespace(namespace)
    return CatalogTitleIndexResponse(
        **db_metadata_catalog_handler.get_identity_conflict_state(namespace)
    )


@protected_route(router.post, "/index", [Scope.USERS_WRITE], status_code=202)
def prepare_identity_conflict_index(
    request: Request, namespace: str
) -> CatalogTitleIndexResponse:
    _require_curation_enabled(request)
    _namespace(namespace)
    try:
        _schedule_identity_conflicts(namespace)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="identity conflict queue unavailable"
        ) from error
    return CatalogTitleIndexResponse(
        **db_metadata_catalog_handler.get_identity_conflict_state(namespace)
    )


@protected_route(router.get, "", [Scope.USERS_READ])
def list_identity_conflicts(
    request: Request,
    namespace: str,
    kind: Literal["provider_collision", "identity_multiplicity"] | None = None,
    provider: str | None = None,
    platform: str | None = None,
    status: Literal["unreviewed", "confirmed", "not_conflict"] | None = None,
    sort: Literal["id_asc", "id_desc", "oldest", "newest"] = "id_asc",
    since: datetime | None = None,
    until: datetime | None = None,
    cursor: str | None = None,
    limit: int = 50,
) -> CatalogIdentityConflictPage:
    _require_curation_enabled(request)
    _namespace(namespace)
    if (
        not 1 <= limit <= 100
        or (platform is not None and len(platform) > 120)
        or (cursor and len(cursor) > 4096)
    ):
        raise HTTPException(status_code=422, detail="invalid identity conflict filters")
    if provider is not None:
        provider = canonical_provider(provider)
        if provider is None:
            raise HTTPException(status_code=422, detail="invalid provider")
    if (since is not None and since.utcoffset() is None) or (
        until is not None and until.utcoffset() is None
    ):
        raise HTTPException(status_code=422, detail="conflict dates require a timezone")
    if since is not None:
        since = since.astimezone(UTC)
    if until is not None:
        until = until.astimezone(UTC)
    if since is not None and until is not None and since >= until:
        raise HTTPException(status_code=422, detail="invalid conflict date range")
    try:
        return CatalogIdentityConflictPage(
            **db_metadata_catalog_handler.list_identity_conflicts(
                namespace,
                kind,
                provider,
                platform,
                status,
                sort,
                cursor,
                limit,
                since,
                until,
            )
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/{group_id}", [Scope.USERS_READ])
def get_identity_conflict(
    request: Request,
    group_id: str,
    namespace: str,
    after: str | None = None,
    limit: int = 50,
) -> CatalogIdentityConflictDetail:
    _require_curation_enabled(request)
    _namespace(namespace)
    if (
        not _KEY.fullmatch(group_id)
        or (after is not None and not _KEY.fullmatch(after))
        or not 1 <= limit <= 100
    ):
        raise HTTPException(
            status_code=422, detail="invalid identity conflict pagination"
        )
    try:
        return CatalogIdentityConflictDetail(
            **db_metadata_catalog_handler.get_identity_conflict_members(
                namespace, group_id, after, limit
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/{group_id}/decisions", [Scope.USERS_READ])
def list_identity_conflict_decisions(
    request: Request,
    group_id: str,
    namespace: str,
    after_revision: int = 0,
    limit: int = 50,
) -> CatalogIdentityConflictDecisionPage:
    _require_curation_enabled(request)
    _namespace(namespace)
    if not _KEY.fullmatch(group_id) or after_revision < 0 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid decision pagination")
    try:
        return CatalogIdentityConflictDecisionPage(
            **db_metadata_catalog_handler.list_identity_conflict_decisions(
                namespace, group_id, after_revision, limit
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@protected_route(router.post, "/{group_id}/review", [Scope.USERS_WRITE])
def review_identity_conflict(
    request: Request,
    group_id: str,
    namespace: str,
    payload: CatalogIdentityConflictReview,
) -> CatalogIdentityConflictItem:
    _require_curation_enabled(request)
    _namespace(namespace)
    if not _KEY.fullmatch(group_id):
        raise HTTPException(status_code=422, detail="invalid conflict identity")
    try:
        return CatalogIdentityConflictItem(
            **db_metadata_catalog_handler.review_identity_conflict(
                namespace, group_id, actor_id=request.user.id, **payload.model_dump()
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
