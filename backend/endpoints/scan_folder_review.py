"""Authenticated, local-only mapping inventory and folder review."""

import stat
from pathlib import PurePosixPath

from fastapi import HTTPException, Query, Request

from decorators.auth import protected_route
from endpoints.responses.scan_folder_review import (
    FolderDecisionRequest,
    FolderDecisionResult,
    FolderReviewInventory,
    FolderRevokeRequest,
)
from exceptions.storage_exceptions import StorageResolutionError
from handler.auth.constants import Scope
from handler.filesystem.storage_policy import StorageOperation
from handler.filesystem.storage_resolver import normalize_relative_path
from handler.scan_folder_inventory import (
    begin_folder_inventory,
    continue_folder_inventory,
)
from handler.scan_folder_review import decide_folder, get_review_inventory
from handler.storage.read_context import MappingReadContext
from utils.router import APIRouter

router = APIRouter(prefix="/scan-folder-review", tags=["scan-folder-review"])


def _call(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except StorageResolutionError as error:
        raise HTTPException(409, error.code) from None
    except (ValueError, OSError):
        raise HTTPException(409, "inventory_refresh_required") from None


def _scope(mapping_id, revision, path):
    path = normalize_relative_path(path, allow_root=True)
    if not path:
        return "", None
    context = MappingReadContext(mapping_id, revision)
    with context.open(StorageOperation.STAT, path) as source:
        mode = source.stat().st_mode
    context.boundary()
    if stat.S_ISDIR(mode):
        return path, None
    if not stat.S_ISREG(mode):
        raise ValueError("invalid_inventory_scope")
    parent = str(PurePosixPath(path).parent)
    return ("" if parent == "." else parent), path


@protected_route(
    router.get, "/inventory", [Scope.TASKS_RUN], response_model=FolderReviewInventory
)
def inventory(
    request: Request,
    mapping_id: int = Query(gt=0),
    revision: int = Query(gt=0),
    scope: str = Query(default="", max_length=700),
    run_id: str | None = Query(default=None, pattern=r"^[0-9a-f]{64}$"),
    generation: int | None = Query(default=None, gt=0),
    advance: bool = False,
    case_cursor: int = Query(default=0, ge=0),
    work_cursor: int = Query(default=0, ge=0),
    observation_cursor: int = Query(default=0, ge=0),
):
    actual_scope, selected = _call(_scope, mapping_id, revision, scope)
    if (run_id is None) != (generation is None):
        raise HTTPException(422, "inventory_reference_required")
    if run_id is None:
        run = _call(
            begin_folder_inventory, mapping_id, revision, request.user.id, actual_scope
        )
        run_id, generation = run.run_id, run.generation
    elif advance:
        # Verify scope before advancing the capability.
        _call(
            get_review_inventory,
            mapping_id,
            revision,
            request.user.id,
            run_id,
            generation,
            actual_scope,
            selected,
        )
        run = _call(
            continue_folder_inventory,
            mapping_id,
            revision,
            request.user.id,
            run_id,
            generation,
        )
        generation = run.generation
    return _call(
        get_review_inventory,
        mapping_id,
        revision,
        request.user.id,
        run_id,
        generation,
        actual_scope,
        selected,
        case_cursor,
        (work_cursor, observation_cursor),
    )


@protected_route(
    router.post, "/decisions", [Scope.TASKS_RUN], response_model=FolderDecisionResult
)
def decide(request: Request, body: FolderDecisionRequest):
    return _call(decide_folder, request.user.id, body)


@protected_route(
    router.post,
    "/decisions/{decision_id}/revoke",
    [Scope.TASKS_RUN],
    response_model=FolderDecisionResult,
)
def revoke(request: Request, decision_id: int, body: FolderRevokeRequest):
    return _call(decide_folder, request.user.id, body, decision_id)
