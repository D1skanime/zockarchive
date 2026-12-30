"""Confirmed editorial task jobs, progress and guarded reversal."""

from fastapi import HTTPException, Request

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.metadata_catalog_selection import _credential
from endpoints.responses.metadata_catalog_editorial_job import (
    EditorialJobConfirm,
    EditorialJobEventPage,
    EditorialJobPage,
    EditorialJobResponse,
    EditorialJobResultPage,
)
from handler.auth.constants import Scope
from handler.metadata_catalog.editorial_job import (
    confirm_job,
    fail_job_enqueue,
    get_job,
    list_job_events,
    list_job_results,
    list_jobs,
    retry_job,
    start_undo,
)
from handler.metadata_catalog.editorial_job_worker import run_editorial_job
from handler.redis_handler import low_prio_queue
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog/curation", tags=["metadata-catalog"])


def _enqueue(job_id: str, undo: bool) -> None:
    try:
        queue_id = f"za-catalog-job-{job_id}{'-undo' if undo else ''}"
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
                run_editorial_job,
                args=(job_id, undo),
                timeout=3600,
                job_id=queue_id,
                unique=True,
            )
    except Exception as error:
        fail_job_enqueue(job_id)
        raise HTTPException(
            status_code=503, detail="editorial job queue unavailable"
        ) from error


def _response_or_error(func, *args):
    try:
        return func(*args)
    except LookupError as error:
        raise HTTPException(
            status_code=404, detail="editorial job not found"
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


def _enqueue_result(request, result):
    if result["state"] in {
        "queued",
        "validating",
        "running",
        "undo_queued",
        "undoing",
    } or (
        result["state"] == "stale" and result["processed_count"] < result["total_count"]
    ):
        try:
            _enqueue(result["id"], result["state"] in {"undo_queued", "undoing"})
        except HTTPException:
            result = _response_or_error(
                get_job, request.user.id, _credential(request), result["id"]
            )
    return EditorialJobResponse(**result)


@protected_route(
    router.post,
    "/selections/{selection_id}/confirm",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def confirm_editorial_job(
    request: Request, selection_id: str, payload: EditorialJobConfirm
) -> EditorialJobResponse:
    _require_curation_enabled(request)
    result = _response_or_error(
        confirm_job,
        request.user.id,
        _credential(request),
        selection_id,
        payload.expected_revision,
        payload.preview_attempt,
    )
    return _enqueue_result(request, result)


@protected_route(
    router.get, "/editorial-jobs/{job_id}", [Scope.USERS_READ, Scope.USERS_WRITE]
)
def get_editorial_job(request: Request, job_id: str) -> EditorialJobResponse:
    _require_curation_enabled(request)
    return EditorialJobResponse(
        **_response_or_error(get_job, request.user.id, _credential(request), job_id)
    )


@protected_route(router.get, "/editorial-jobs", [Scope.USERS_READ, Scope.USERS_WRITE])
def list_editorial_jobs(
    request: Request, after: str = "", limit: int = 50
) -> EditorialJobPage:
    _require_curation_enabled(request)
    if len(after) > 36 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid job pagination")
    return EditorialJobPage(
        **_response_or_error(
            list_jobs, request.user.id, _credential(request), after, limit
        )
    )


@protected_route(
    router.post,
    "/editorial-jobs/{job_id}/retry",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def retry_editorial_job(request: Request, job_id: str) -> EditorialJobResponse:
    _require_curation_enabled(request)
    return _enqueue_result(
        request,
        _response_or_error(retry_job, request.user.id, _credential(request), job_id),
    )


@protected_route(
    router.post,
    "/editorial-jobs/{job_id}/undo",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def undo_editorial_job(request: Request, job_id: str) -> EditorialJobResponse:
    _require_curation_enabled(request)
    return _enqueue_result(
        request,
        _response_or_error(start_undo, request.user.id, _credential(request), job_id),
    )


@protected_route(
    router.get,
    "/editorial-jobs/{job_id}/results",
    [Scope.USERS_READ, Scope.USERS_WRITE],
)
def get_editorial_job_results(
    request: Request, job_id: str, after: str = "", limit: int = 50
) -> EditorialJobResultPage:
    _require_curation_enabled(request)
    if len(after) > 80 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid result pagination")
    return EditorialJobResultPage(
        **_response_or_error(
            list_job_results,
            request.user.id,
            _credential(request),
            job_id,
            after,
            limit,
        )
    )


@protected_route(
    router.get, "/editorial-jobs/{job_id}/events", [Scope.USERS_READ, Scope.USERS_WRITE]
)
def get_editorial_job_events(
    request: Request, job_id: str, after_id: int = 0, limit: int = 50
) -> EditorialJobEventPage:
    _require_curation_enabled(request)
    if after_id < 0 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid event pagination")
    return EditorialJobEventPage(
        **_response_or_error(
            list_job_events,
            request.user.id,
            _credential(request),
            job_id,
            after_id,
            limit,
        )
    )
