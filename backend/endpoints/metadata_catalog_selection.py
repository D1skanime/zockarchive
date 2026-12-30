"""Private, actor-bound editorial selections for bounded background work."""

from fastapi import HTTPException, Request

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.responses.metadata_catalog_selection import (
    EditorialSelectionCreate,
    EditorialSelectionMembershipChange,
    EditorialSelectionMembershipItem,
    EditorialSelectionMembershipRequest,
    EditorialSelectionPreviewRequest,
    EditorialSelectionRecoveryItem,
    EditorialSelectionResponse,
)
from handler.auth.constants import Scope
from handler.metadata_catalog.editorial_selection import (
    create_selection,
    delete_selection,
    fail_selection_enqueue,
    get_selection,
    retry_selection,
    start_preview,
)
from handler.metadata_catalog.editorial_selection_membership import (
    change_selection_membership,
    selection_membership,
)
from handler.metadata_catalog.editorial_selection_preview import build_editorial_preview
from handler.metadata_catalog.editorial_selection_recovery import (
    discard_recoverable,
    list_recoverable,
)
from handler.metadata_catalog.editorial_selection_worker import (
    build_editorial_selection,
)
from handler.redis_handler import low_prio_queue
from utils.router import APIRouter

router = APIRouter(
    prefix="/metadata-catalog/curation/selections", tags=["metadata-catalog"]
)


def _credential(request: Request) -> int | None:
    return getattr(request.state, "client_token_id", None)


def _queue(selection_id: str) -> None:
    job_id = f"za-catalog-selection-{selection_id}"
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
            build_editorial_selection,
            args=(selection_id,),
            timeout=3600,
            job_id=job_id,
            unique=True,
        )


def _enqueue_or_fail(selection_id: str) -> None:
    try:
        _queue(selection_id)
    except Exception as error:
        fail_selection_enqueue(selection_id)
        raise HTTPException(
            status_code=503, detail="selection queue unavailable"
        ) from error


def _enqueue_preview_or_fail(
    selection_id: str, revision: int, action: str, attempt: int
) -> None:
    try:
        job_id = f"za-catalog-preview-{selection_id}-{attempt}"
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
                build_editorial_preview,
                args=(selection_id, revision, action, attempt),
                timeout=3600,
                job_id=job_id,
                unique=True,
            )
    except Exception as error:
        fail_selection_enqueue(selection_id)
        raise HTTPException(
            status_code=503, detail="selection queue unavailable"
        ) from error


@protected_route(
    router.post, "", [Scope.USERS_READ, Scope.USERS_WRITE], status_code=202
)
def create_editorial_selection(
    request: Request, payload: EditorialSelectionCreate
) -> EditorialSelectionResponse:
    _require_curation_enabled(request)
    try:
        result = create_selection(
            request.user.id,
            _credential(request),
            payload.namespace,
            payload.target,
            payload.mode,
            payload.filters.model_dump(),
        )
    except LookupError as error:
        raise HTTPException(
            status_code=404, detail="selection source unavailable"
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if result["state"] == "building":
        try:
            _enqueue_or_fail(result["id"])
        except HTTPException:
            result = get_selection(request.user.id, _credential(request), result["id"])
    return EditorialSelectionResponse(**result)


@protected_route(router.get, "/recovery", [Scope.USERS_READ, Scope.USERS_WRITE])
def recoverable_selections(request: Request) -> list[EditorialSelectionRecoveryItem]:
    _require_curation_enabled(request)
    try:
        return [
            EditorialSelectionRecoveryItem(**item)
            for item in list_recoverable(request.user.id, _credential(request))
        ]
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.delete,
    "/recovery/{selection_id}",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=204,
)
def discard_recoverable_selection(request: Request, selection_id: str) -> None:
    _require_curation_enabled(request)
    try:
        discard_recoverable(request.user.id, _credential(request), selection_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail="selection not found") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/{selection_id}", [Scope.USERS_READ, Scope.USERS_WRITE])
def get_editorial_selection(
    request: Request, selection_id: str
) -> EditorialSelectionResponse:
    _require_curation_enabled(request)
    try:
        return EditorialSelectionResponse(
            **get_selection(request.user.id, _credential(request), selection_id)
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail="selection not found") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.delete,
    "/{selection_id}",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=204,
)
def delete_editorial_selection(request: Request, selection_id: str) -> None:
    _require_curation_enabled(request)
    try:
        delete_selection(request.user.id, _credential(request), selection_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail="selection not found") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.post,
    "/{selection_id}/retry",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def retry_editorial_selection(
    request: Request, selection_id: str
) -> EditorialSelectionResponse:
    _require_curation_enabled(request)
    try:
        result = get_selection(request.user.id, _credential(request), selection_id)
        if result["state"] == "failed":
            result = retry_selection(
                request.user.id, _credential(request), selection_id
            )
        elif result["state"] not in {"building", "validating", "previewing"}:
            raise ValueError("selection_not_retryable")
    except LookupError as error:
        raise HTTPException(status_code=404, detail="selection not found") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    try:
        if result["state"] == "previewing":
            _enqueue_preview_or_fail(
                selection_id,
                result["revision"],
                result["preview_action"],
                result["preview_attempt"],
            )
        else:
            _enqueue_or_fail(selection_id)
    except HTTPException:
        result = get_selection(request.user.id, _credential(request), selection_id)
    return EditorialSelectionResponse(**result)


@protected_route(
    router.post, "/{selection_id}/members", [Scope.USERS_READ, Scope.USERS_WRITE]
)
def change_editorial_selection_members(
    request: Request, selection_id: str, payload: EditorialSelectionMembershipChange
) -> EditorialSelectionResponse:
    _require_curation_enabled(request)
    try:
        return EditorialSelectionResponse(
            **change_selection_membership(
                request.user.id,
                _credential(request),
                selection_id,
                payload.expected_revision,
                payload.source_ids,
                payload.excluded,
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail="selection not found") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.post, "/{selection_id}/membership", [Scope.USERS_READ, Scope.USERS_WRITE]
)
def get_editorial_selection_membership(
    request: Request, selection_id: str, payload: EditorialSelectionMembershipRequest
) -> list[EditorialSelectionMembershipItem]:
    _require_curation_enabled(request)
    try:
        return [
            EditorialSelectionMembershipItem(**item)
            for item in selection_membership(
                request.user.id, _credential(request), selection_id, payload.source_ids
            )
        ]
    except LookupError as error:
        raise HTTPException(status_code=404, detail="selection not found") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.post,
    "/{selection_id}/preview",
    [Scope.USERS_READ, Scope.USERS_WRITE],
    status_code=202,
)
def preview_editorial_selection(
    request: Request, selection_id: str, payload: EditorialSelectionPreviewRequest
) -> EditorialSelectionResponse:
    _require_curation_enabled(request)
    try:
        result = start_preview(
            request.user.id,
            _credential(request),
            selection_id,
            payload.expected_revision,
            payload.action,
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail="selection not found") from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if result["state"] == "previewing":
        try:
            _enqueue_preview_or_fail(
                selection_id,
                result["revision"],
                payload.action,
                result["preview_attempt"],
            )
        except HTTPException:
            result = get_selection(request.user.id, _credential(request), selection_id)
    return EditorialSelectionResponse(**result)
