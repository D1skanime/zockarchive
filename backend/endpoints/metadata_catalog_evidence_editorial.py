"""Protected, paginated community evidence index and editorial decisions."""

from typing import Literal

from fastapi import HTTPException, Request

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.responses.metadata_catalog import CatalogTitleIndexResponse
from endpoints.responses.metadata_catalog_evidence_editorial import (
    CatalogEvidencePage,
    CatalogEvidenceReviewHistory,
    CatalogEvidenceReviewResponse,
    CatalogEvidenceReviewWrite,
    CatalogEvidenceWithdrawalHistory,
)
from handler.auth.constants import Scope
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.metadata_catalog.evidence_index_build import build_evidence_index
from handler.metadata_catalog.evidence_index_service import (
    evidence_index_status,
    fail_evidence_index_enqueue,
    prepare_evidence_index,
)
from handler.metadata_catalog.evidence_list import list_evidence
from handler.metadata_catalog.evidence_review import (
    evidence_review_history,
    review_evidence,
)
from handler.metadata_catalog.evidence_withdrawal_history import withdrawal_history
from handler.redis_handler import low_prio_queue
from utils.router import APIRouter

router = APIRouter(
    prefix="/metadata-catalog/curation/evidence", tags=["metadata-catalog"]
)


def _validate(namespace: str, generation_id: int | None) -> None:
    if (
        not namespace
        or len(namespace) > 120
        or (generation_id is not None and generation_id < 1)
    ):
        raise HTTPException(
            status_code=422, detail="invalid evidence namespace or generation"
        )


def _result(func, *args):
    try:
        return func(*args)
    except LookupError as error:
        raise HTTPException(
            status_code=404, detail="evidence or generation not found"
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/index", [Scope.USERS_READ])
def evidence_index(
    request: Request, namespace: str, generation_id: int | None = None
) -> CatalogTitleIndexResponse:
    _require_curation_enabled(request)
    _validate(namespace, generation_id)
    return CatalogTitleIndexResponse(
        **_result(evidence_index_status, namespace, generation_id)
    )


@protected_route(router.post, "/index", [Scope.USERS_WRITE], status_code=202)
def build_index(
    request: Request, namespace: str, generation_id: int | None = None
) -> CatalogTitleIndexResponse:
    _require_curation_enabled(request)
    _validate(namespace, generation_id)
    actual_id, state = _result(prepare_evidence_index, namespace, generation_id)
    if state != "ready":
        try:
            job_id = f"za-catalog-evidence-index-{actual_id}"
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
                    build_evidence_index,
                    args=(actual_id,),
                    timeout=3600,
                    job_id=job_id,
                    unique=True,
                )
        except Exception as error:
            fail_evidence_index_enqueue(actual_id)
            raise HTTPException(
                status_code=503, detail="evidence index queue unavailable"
            ) from error
    return CatalogTitleIndexResponse(
        **_result(evidence_index_status, namespace, actual_id)
    )


@protected_route(router.get, "", [Scope.USERS_READ])
def evidence_page(
    request: Request,
    namespace: str,
    generation_id: int | None = None,
    evidence_id: int | None = None,
    catalog_id: str | None = None,
    platform: str | None = None,
    provider: str | None = None,
    source_namespace: str | None = None,
    language: str | None = None,
    region: str | None = None,
    category: (
        Literal[
            "provider_reference",
            "alternative_title",
            "region_context",
            "edition_context",
            "unknown",
        ]
        | None
    ) = None,
    evidence_state: Literal["active", "conflicted", "tombstoned"] | None = None,
    review_status: (
        Literal[
            "unreviewed", "in_review", "approved", "rejected", "withdrawal_requested"
        ]
        | None
    ) = None,
    validity: Literal["valid", "invalid", "unknown"] | None = None,
    sort: Literal["id_asc", "id_desc"] = "id_asc",
    cursor: str | None = None,
    limit: int = 50,
) -> CatalogEvidencePage:
    _require_curation_enabled(request)
    _validate(namespace, generation_id)
    if (
        not 1 <= limit <= 100
        or (evidence_id is not None and evidence_id < 1)
        or (cursor and len(cursor) > 4096)
        or any(
            value is not None and (not value or len(value) > maximum)
            for value, maximum in (
                (catalog_id, 64),
                (platform, 120),
                (source_namespace, 120),
                (language, 35),
                (region, 120),
            )
        )
    ):
        raise HTTPException(status_code=422, detail="invalid evidence filters")
    if provider is not None:
        provider = canonical_provider(provider)
        if provider is None:
            raise HTTPException(status_code=422, detail="invalid provider")
    filters = {
        "evidence_id": evidence_id,
        "catalog_id": catalog_id,
        "platform": platform,
        "provider": provider,
        "source_namespace": source_namespace,
        "language": language,
        "region": region,
        "category": category,
        "evidence_state": evidence_state,
        "review_status": review_status,
        "validity": validity,
    }
    return CatalogEvidencePage(
        **_result(list_evidence, namespace, generation_id, filters, sort, cursor, limit)
    )


@protected_route(
    router.post, "/{evidence_id}/review", [Scope.USERS_READ, Scope.USERS_WRITE]
)
def decide_evidence(
    request: Request,
    evidence_id: int,
    namespace: str,
    payload: CatalogEvidenceReviewWrite,
) -> CatalogEvidenceReviewResponse:
    _require_curation_enabled(request)
    _validate(namespace, payload.expected_generation)
    if evidence_id < 1:
        raise HTTPException(status_code=422, detail="invalid evidence id")
    return CatalogEvidenceReviewResponse(
        **_result(
            review_evidence,
            namespace,
            evidence_id,
            request.user.id,
            payload.expected_generation,
            payload.expected_projection,
            payload.expected_evidence_revision,
            payload.expected_review_revision,
            payload.status,
            payload.reason,
        )
    )


@protected_route(router.get, "/{evidence_id}/history", [Scope.USERS_READ])
def evidence_history(
    request: Request,
    evidence_id: int,
    namespace: str,
    generation_id: int,
    after: int | None = None,
    limit: int = 50,
) -> CatalogEvidenceReviewHistory:
    _require_curation_enabled(request)
    _validate(namespace, generation_id)
    if evidence_id < 1 or (after is not None and after < 1) or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid evidence history page")
    return CatalogEvidenceReviewHistory(
        **_result(
            evidence_review_history, namespace, generation_id, evidence_id, after, limit
        )
    )


@protected_route(router.get, "/{evidence_id}/withdrawals", [Scope.USERS_READ])
def evidence_withdrawals(
    request: Request,
    evidence_id: int,
    namespace: str,
    generation_id: int,
    after: int | None = None,
    limit: int = 50,
) -> CatalogEvidenceWithdrawalHistory:
    _require_curation_enabled(request)
    _validate(namespace, generation_id)
    if evidence_id < 1 or (after is not None and after < 1) or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid withdrawal history page")
    return CatalogEvidenceWithdrawalHistory(
        **_result(
            withdrawal_history, namespace, generation_id, evidence_id, after, limit
        )
    )
