"""Publisher-only preparation and bounded access to unsigned artifacts."""

from fastapi import HTTPException, Request
from fastapi.responses import Response
from sqlalchemy.exc import IntegrityError

from config import METADATA_CATALOG_CURATION_OWNER_USERNAME
from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.metadata_catalog_selection import _credential
from endpoints.responses.metadata_catalog_publication import (
    PublicationChangePage,
    PublicationConfirm,
    PublicationHistoryPage,
    PublicationPreviewPage,
    PublicationResponse,
    PublicationShardPage,
    WithdrawalPublicationConfirm,
)
from handler.auth.constants import Scope
from handler.metadata_catalog.publication_history import list_publications
from handler.metadata_catalog.publication_preview_detail import package_preview_page
from handler.metadata_catalog.publication_service import (
    confirm_publication,
    fail_publication_enqueue,
    get_publication,
    publication_artifact,
    publication_changes,
    publication_shards,
    retry_publication,
)
from handler.metadata_catalog.publication_worker import run_publication
from handler.redis_handler import low_prio_queue
from models.user import Role
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog/curation", tags=["metadata-catalog"])


def _publisher_request(request: Request) -> None:
    _require_curation_enabled(request)
    if (
        not METADATA_CATALOG_CURATION_OWNER_USERNAME
        or request.user.role != Role.ADMIN
        or request.user.username != METADATA_CATALOG_CURATION_OWNER_USERNAME
        or Scope.USERS_WRITE not in request.auth.scopes
    ):
        raise HTTPException(status_code=403, detail="publisher authority required")


def _result(call, *args):
    try:
        return call(*args)
    except IntegrityError:
        raise HTTPException(
            status_code=409, detail="publication already exists"
        ) from None
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


def _enqueue(publication_id: str) -> None:
    try:
        queue_id = f"za-catalog-publication-{publication_id}"
        job = low_prio_queue.fetch_job(queue_id)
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
                run_publication,
                args=(publication_id,),
                timeout=3600,
                job_id=queue_id,
                unique=True,
            )
    except Exception:
        fail_publication_enqueue(publication_id)
        raise HTTPException(
            status_code=503, detail="publication queue unavailable"
        ) from None


@protected_route(
    router.get,
    "/selections/{selection_id}/package-preview",
    [Scope.USERS_READ, Scope.USERS_WRITE],
)
def preview_package_fields(
    request: Request,
    selection_id: str,
    revision: int,
    attempt: int,
    after: int = 0,
    limit: int = 50,
) -> PublicationPreviewPage:
    _require_curation_enabled(request)
    if revision < 1 or attempt < 1 or after < 0 or not 1 <= limit <= 100:
        raise HTTPException(
            status_code=422, detail="invalid publication preview pagination"
        )
    return PublicationPreviewPage(
        **_result(
            package_preview_page,
            request.user.id,
            _credential(request),
            selection_id,
            revision,
            attempt,
            after,
            limit,
        )
    )


@protected_route(
    router.post,
    "/selections/{selection_id}/publications",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def confirm_package_publication(
    request: Request, selection_id: str, payload: PublicationConfirm
) -> PublicationResponse:
    _publisher_request(request)
    result = _result(
        confirm_publication,
        request.user.id,
        _credential(request),
        selection_id,
        payload.expected_revision,
        payload.preview_attempt,
        payload.release_id,
        payload.base_public_confirmed,
        payload.package_mode,
    )
    if result["state"] == "queued":
        try:
            _enqueue(result["id"])
        except HTTPException:
            result = _result(
                get_publication, request.user.id, _credential(request), result["id"]
            )
    return PublicationResponse(**result)


@protected_route(
    router.post,
    "/evidence/{evidence_id}/withdrawal-publications",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def confirm_evidence_withdrawal(
    request: Request, evidence_id: int, payload: WithdrawalPublicationConfirm
) -> PublicationResponse:
    from handler.metadata_catalog.withdrawal_publication import (
        confirm_withdrawal_publication,
    )

    _publisher_request(request)
    result = _result(
        confirm_withdrawal_publication,
        request.user.id,
        _credential(request),
        payload.namespace,
        evidence_id,
        payload.generation_id,
        payload.projection_version,
        payload.evidence_revision,
        payload.review_revision,
        payload.evidence_key,
        payload.release_id,
        payload.base_public_confirmed,
        payload.idempotency_key,
    )
    if result["state"] == "queued":
        try:
            _enqueue(result["id"])
        except HTTPException:
            result = _result(
                get_publication, request.user.id, _credential(request), result["id"]
            )
    return PublicationResponse(**result)


@protected_route(router.get, "/publications", [Scope.USERS_READ, Scope.USERS_WRITE])
def publisher_history(
    request: Request, namespace: str, cursor: str | None = None, limit: int = 50
) -> PublicationHistoryPage:
    _publisher_request(request)
    if (
        not 1 <= len(namespace) <= 120
        or not 1 <= limit <= 100
        or (cursor and len(cursor) > 4096)
    ):
        raise HTTPException(status_code=422, detail="invalid publication pagination")
    return PublicationHistoryPage(
        **_result(
            list_publications,
            request.user.id,
            _credential(request),
            namespace,
            cursor,
            limit,
        )
    )


@protected_route(
    router.get, "/publications/{publication_id}", [Scope.USERS_READ, Scope.USERS_WRITE]
)
def publication_status(request: Request, publication_id: str) -> PublicationResponse:
    _publisher_request(request)
    return PublicationResponse(
        **_result(
            get_publication, request.user.id, _credential(request), publication_id
        )
    )


@protected_route(
    router.post,
    "/publications/{publication_id}/retry",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def publication_retry(request: Request, publication_id: str) -> PublicationResponse:
    _publisher_request(request)
    try:
        queued = low_prio_queue.fetch_job(f"za-catalog-publication-{publication_id}")
        status = queued.get_status() if queued is not None else None
        if queued is not None and getattr(status, "value", status) in {
            "queued",
            "started",
            "deferred",
            "scheduled",
        }:
            raise HTTPException(status_code=409, detail="publication worker is active")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=503, detail="publication queue unavailable"
        ) from None
    result = _result(
        retry_publication, request.user.id, _credential(request), publication_id
    )
    try:
        _enqueue(publication_id)
    except HTTPException:
        result = _result(
            get_publication, request.user.id, _credential(request), publication_id
        )
    return PublicationResponse(**result)


@protected_route(
    router.get,
    "/publications/{publication_id}/changes",
    [Scope.USERS_READ, Scope.USERS_WRITE],
)
def get_publication_changes(
    request: Request,
    publication_id: str,
    after: int = 0,
    limit: int = 50,
    outcome: str | None = None,
    field_name: str | None = None,
    locale: str | None = None,
    platform: str | None = None,
) -> PublicationChangePage:
    _publisher_request(request)
    if (
        after < 0
        or not 1 <= limit <= 100
        or any(
            value is not None and len(value) > 120
            for value in (outcome, field_name, locale, platform)
        )
    ):
        raise HTTPException(status_code=422, detail="invalid publication filters")
    return PublicationChangePage(
        **_result(
            publication_changes,
            request.user.id,
            _credential(request),
            publication_id,
            after,
            limit,
            outcome,
            field_name,
            locale,
            platform,
        )
    )


@protected_route(
    router.get,
    "/publications/{publication_id}/shards",
    [Scope.USERS_READ, Scope.USERS_WRITE],
)
def get_publication_shards(
    request: Request, publication_id: str, after: int = 0, limit: int = 50
) -> PublicationShardPage:
    _publisher_request(request)
    if after < 0 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid shard pagination")
    return PublicationShardPage(
        **_result(
            publication_shards,
            request.user.id,
            _credential(request),
            publication_id,
            after,
            limit,
        )
    )


@protected_route(
    router.get,
    "/publications/{publication_id}/manifest",
    [Scope.USERS_READ, Scope.USERS_WRITE],
)
def get_publication_manifest(request: Request, publication_id: str) -> Response:
    _publisher_request(request)
    name, content = _result(
        publication_artifact,
        request.user.id,
        _credential(request),
        publication_id,
        None,
    )
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )


@protected_route(
    router.get,
    "/publications/{publication_id}/shards/{ordinal}",
    [Scope.USERS_READ, Scope.USERS_WRITE],
)
def get_publication_shard(
    request: Request, publication_id: str, ordinal: int
) -> Response:
    _publisher_request(request)
    if ordinal < 1:
        raise HTTPException(status_code=422, detail="invalid shard")
    name, content = _result(
        publication_artifact,
        request.user.id,
        _credential(request),
        publication_id,
        ordinal,
    )
    return Response(
        content=content,
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
