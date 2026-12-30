"""Protected contribution listing, provider projection and individual review."""

import hashlib
from typing import Literal

from fastapi import HTTPException, Request

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.responses.metadata_catalog import (
    CatalogContributionDetail,
    CatalogContributionHistory,
    CatalogContributionPage,
    CatalogContributionReview,
    CatalogContributionReviewResult,
    CatalogIdentifierContributionCheck,
    CatalogIdentifierMemberPage,
    CatalogProviderIndexResponse,
)
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from handler.metadata_catalog.contribution_provider_build import (
    build_contribution_providers,
)
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.redis_handler import low_prio_queue
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog", tags=["metadata-catalog"])


@protected_route(
    router.get, "/curation/contribution-provider-index", [Scope.USERS_READ]
)
def get_contribution_provider_index(
    request: Request, namespace: str
) -> CatalogProviderIndexResponse:
    """Return historical provider-index progress for one namespace."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")
    return CatalogProviderIndexResponse(
        **db_metadata_catalog_handler.get_contribution_provider_state(namespace)
    )


@protected_route(
    router.post,
    "/curation/contribution-provider-index",
    [Scope.USERS_WRITE],
    status_code=202,
)
def prepare_contribution_provider_index(
    request: Request, namespace: str
) -> CatalogProviderIndexResponse:
    """Queue or resume provider labels for existing private contributions."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")
    state = db_metadata_catalog_handler.prepare_contribution_provider_index(namespace)
    if state != "ready":
        try:
            job_id = f"za-catalog-provider-index-{hashlib.sha256(namespace.encode()).hexdigest()}"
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
                    build_contribution_providers,
                    args=(namespace,),
                    timeout=3600,
                    job_id=job_id,
                    unique=True,
                )
        except Exception as error:
            db_metadata_catalog_handler.fail_contribution_provider_enqueue(namespace)
            raise HTTPException(
                status_code=503, detail="provider index queue unavailable"
            ) from error
    return CatalogProviderIndexResponse(
        **db_metadata_catalog_handler.get_contribution_provider_state(namespace)
    )


@protected_route(router.get, "/curation/contributions", [Scope.USERS_READ])
def list_curation_contributions(
    request: Request,
    namespace: str,
    field: str | None = None,
    locale: str | None = None,
    platform: str | None = None,
    provider: str | None = None,
    status: str | None = None,
    query: str | None = None,
    sort: Literal["id_asc", "id_desc", "oldest", "newest"] = "id_asc",
    cursor: str | None = None,
    limit: int = 50,
) -> CatalogContributionPage:
    """List only persisted private draft fields for an enabled editorial owner."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid contribution bounds")
    if any(
        value and len(value) > bound
        for value, bound in (
            (field, 64),
            (locale, 35),
            (platform, 120),
            (provider, 120),
            (query, 255),
            (cursor, 4096),
        )
    ):
        raise HTTPException(status_code=422, detail="invalid contribution filter")
    if status is not None and status not in {
        "draft",
        "in_review",
        "approved",
        "revision_requested",
        "rejected",
        "withdrawn",
        "conflicted",
    }:
        raise HTTPException(status_code=422, detail="invalid review status")
    if provider is not None:
        provider = canonical_provider(provider)
        if provider is None:
            raise HTTPException(status_code=422, detail="invalid provider")
    try:
        return CatalogContributionPage(
            **db_metadata_catalog_handler.list_catalog_contributions(
                namespace=namespace,
                field=field,
                locale=locale,
                platform=platform,
                provider=provider,
                status=status,
                query=query,
                sort=sort,
                cursor=cursor,
                limit=limit,
            )
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/curation/contributions/{field_id}", [Scope.USERS_READ])
def get_curation_contribution(
    request: Request, field_id: int
) -> CatalogContributionDetail:
    """Compare a draft field with its active catalog counterpart where available."""
    _require_curation_enabled(request)
    try:
        return CatalogContributionDetail(
            **db_metadata_catalog_handler.get_catalog_contribution_detail(field_id)
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@protected_route(
    router.get, "/curation/contributions/{field_id}/history", [Scope.USERS_READ]
)
def list_curation_contribution_history(
    request: Request, field_id: int, after_revision: int = 0, limit: int = 50
) -> CatalogContributionHistory:
    """Read recorded decision metadata without returning private earlier values."""
    _require_curation_enabled(request)
    if field_id < 1 or after_revision < 0 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid history pagination")
    try:
        return CatalogContributionHistory(
            **db_metadata_catalog_handler.list_catalog_contribution_history(
                field_id, after_revision, limit
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


def _identifier_subject(session, field_id):
    from sqlalchemy import select

    from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField

    row = session.execute(
        select(CatalogCurationField, CatalogCurationDraft)
        .join(
            CatalogCurationDraft,
            CatalogCurationDraft.id == CatalogCurationField.draft_id,
        )
        .where(CatalogCurationField.id == field_id)
    ).one_or_none()
    if row is None:
        raise LookupError("contribution_not_found")
    field, draft = row
    return draft, field


@protected_route(
    router.get,
    "/curation/contributions/{field_id}/identifier-check",
    [Scope.USERS_READ],
)
def identifier_contribution_check(
    request: Request, field_id: int
) -> CatalogIdentifierContributionCheck:
    """Inspect one proposed ID against current, indexed catalog conflicts."""
    from handler.database.base_handler import sync_session
    from handler.metadata_catalog.identifier_contribution_review import identifier_check

    _require_curation_enabled(request)
    try:
        with sync_session() as session:
            draft, field = _identifier_subject(session, field_id)
            return CatalogIdentifierContributionCheck(
                **identifier_check(session, draft, field)
            )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.get,
    "/curation/contributions/{field_id}/identifier-members",
    [Scope.USERS_READ],
)
def identifier_contribution_members(
    request: Request,
    field_id: int,
    kind: Literal["provider_collision", "identity_multiplicity"],
    generation_id: int,
    field_revision: int,
    after: str | None = None,
    limit: int = 50,
) -> CatalogIdentifierMemberPage:
    from handler.database.base_handler import sync_session
    from handler.metadata_catalog.identifier_contribution_review import (
        identifier_member_page,
    )

    _require_curation_enabled(request)
    if (
        not 1 <= limit <= 100
        or generation_id < 1
        or field_revision < 1
        or (
            after is not None
            and (len(after) != 64 or any(c not in "0123456789abcdef" for c in after))
        )
    ):
        raise HTTPException(status_code=422, detail="invalid identifier pagination")
    try:
        with sync_session() as session:
            draft, field = _identifier_subject(session, field_id)
            return CatalogIdentifierMemberPage(
                **identifier_member_page(
                    session,
                    draft,
                    field,
                    kind=kind,
                    generation_id=generation_id,
                    field_revision=field_revision,
                    after=after,
                    limit=limit,
                )
            )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.post, "/curation/contributions/{field_id}/review", [Scope.USERS_WRITE]
)
def review_curation_contribution(
    request: Request,
    field_id: int,
    payload: CatalogContributionReview,
) -> CatalogContributionReviewResult:
    """Make one explicit revision-checked editorial decision."""
    _require_curation_enabled(request)
    try:
        return CatalogContributionReviewResult(
            **db_metadata_catalog_handler.review_catalog_contribution(
                field_id=field_id,
                actor_id=request.user.id,
                **payload.model_dump(),
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
