"""Visibility-scoped intelligence case and history endpoints."""

from datetime import date
from typing import Annotated, Literal

from fastapi import HTTPException, Query, Request, status

from decorators.auth import protected_route
from endpoints.responses.intelligence_review import (
    ReviewCaseDetail,
    ReviewCasesPage,
    ReviewDaysPage,
)
from handler.auth.constants import Scope
from handler.auth.dependencies import get_permissions
from handler.metadata.learning.review_detail_queries import (
    get_review_case,
    get_review_days,
)
from handler.metadata.learning.review_queries import list_review_cases
from utils.router import APIRouter

router = APIRouter(prefix="/intelligence/review", tags=["intelligence-review"])


@protected_route(router.get, "/cases", [Scope.ROMS_READ])
def list_cases(
    request: Request,
    limit: Annotated[int, Query(ge=50, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=2147483647)] = 0,
    search: Annotated[str, Query(max_length=160)] = "",
    platform_id: Annotated[int | None, Query(ge=1)] = None,
    start: date | None = None,
    end: date | None = None,
    status_filter: Annotated[
        Literal["open", "uncertain", "conflict", "confirmed", "revoked", "recognized"]
        | None,
        Query(alias="status"),
    ] = None,
    model_version: Annotated[str | None, Query(max_length=64)] = None,
    group: Annotated[str | None, Query(max_length=64)] = None,
    sort: Literal["priority", "date"] = "priority",
    last_scan: bool = False,
) -> ReviewCasesPage:
    if limit not in (50, 100):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid page size"
        )
    if start is not None and end is not None and start > end:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid date range",
        )
    filters = {
        "search": search,
        "platform_id": platform_id,
        "start": start,
        "end": end,
        "status": status_filter,
        "model_version": model_version,
        "group": group,
        "sort": sort,
        "last_scan": last_scan,
    }
    return ReviewCasesPage.model_validate(
        list_review_cases(
            perms=get_permissions(request), filters=filters, limit=limit, offset=offset
        )
    )


@protected_route(router.get, "/cases/{case_id}", [Scope.ROMS_READ])
def case_detail(
    request: Request,
    case_id: int,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    offset: Annotated[int, Query(ge=0, le=2147483647)] = 0,
) -> ReviewCaseDetail:
    value = get_review_case(
        case_id=case_id, perms=get_permissions(request), limit=limit, offset=offset
    )
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Case not found"
        )
    return ReviewCaseDetail.model_validate(value)


@protected_route(router.get, "/cases/{case_id}/days", [Scope.ROMS_READ])
def case_days(
    request: Request,
    case_id: int,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
    offset: Annotated[int, Query(ge=0, le=2147483647)] = 0,
) -> ReviewDaysPage:
    value = get_review_days(
        case_id=case_id, perms=get_permissions(request), limit=limit, offset=offset
    )
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Case not found"
        )
    return ReviewDaysPage.model_validate(value)
