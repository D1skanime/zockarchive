"""Actor-bound selection and review-only reservation endpoints."""

from fastapi import HTTPException, Request, status

from decorators.auth import protected_route
from endpoints.responses.intelligence_review_selection import (
    ReviewSelectionCreate,
    ReviewSelectionExclusions,
    ReviewSelectionInclusions,
    ReviewSelectionMembership,
    ReviewSelectionResponse,
)
from handler.auth.constants import Scope
from handler.metadata.learning.review_selection import (
    create_selection,
    selection_action,
    selection_membership,
)
from handler.metadata.learning.review_selection_guard import SelectionChanged
from utils.router import APIRouter

router = APIRouter(
    prefix="/intelligence/review/selections", tags=["intelligence-review"]
)


def _respond(func, *args, **kwargs):
    try:
        return ReviewSelectionResponse.model_validate(func(*args, **kwargs))
    except SelectionChanged as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Selection not found"
        ) from exc


@protected_route(router.post, "", [Scope.ROMS_READ, Scope.ROMS_WRITE])
def create(request: Request, payload: ReviewSelectionCreate) -> ReviewSelectionResponse:
    return _respond(
        create_selection,
        request.user.id,
        payload.filters.model_dump(mode="json"),
        payload.mode,
    )


@protected_route(router.get, "/{selection_id}", [Scope.ROMS_READ, Scope.ROMS_WRITE])
def get(request: Request, selection_id: str) -> ReviewSelectionResponse:
    return _respond(selection_action, request.user.id, selection_id, "status")


@protected_route(
    router.post, "/{selection_id}/exclusions", [Scope.ROMS_READ, Scope.ROMS_WRITE]
)
def exclusions(
    request: Request, selection_id: str, payload: ReviewSelectionExclusions
) -> ReviewSelectionResponse:
    return _respond(
        selection_action,
        request.user.id,
        selection_id,
        "exclude",
        payload.case_ids,
        payload.excluded,
    )


@protected_route(
    router.post, "/{selection_id}/inclusions", [Scope.ROMS_READ, Scope.ROMS_WRITE]
)
def inclusions(
    request: Request, selection_id: str, payload: ReviewSelectionInclusions
) -> ReviewSelectionResponse:
    return _respond(
        selection_action, request.user.id, selection_id, "include", payload.case_ids
    )


@protected_route(
    router.post, "/{selection_id}/membership", [Scope.ROMS_READ, Scope.ROMS_WRITE]
)
def membership(
    request: Request, selection_id: str, payload: ReviewSelectionInclusions
) -> list[ReviewSelectionMembership]:
    try:
        return [
            ReviewSelectionMembership.model_validate(item)
            for item in selection_membership(
                request.user.id, selection_id, payload.case_ids
            )
        ]
    except SelectionChanged as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Selection not found"
        ) from exc


@protected_route(
    router.post, "/{selection_id}/preview", [Scope.ROMS_READ, Scope.ROMS_WRITE]
)
def preview(request: Request, selection_id: str) -> ReviewSelectionResponse:
    return _respond(selection_action, request.user.id, selection_id, "preview")


@protected_route(
    router.post, "/{selection_id}/confirm", [Scope.ROMS_READ, Scope.ROMS_WRITE]
)
def confirm(request: Request, selection_id: str) -> ReviewSelectionResponse:
    return _respond(selection_action, request.user.id, selection_id, "confirm")


@protected_route(
    router.post, "/{selection_id}/undo", [Scope.ROMS_READ, Scope.ROMS_WRITE]
)
def undo(request: Request, selection_id: str) -> ReviewSelectionResponse:
    return _respond(selection_action, request.user.id, selection_id, "undo")
