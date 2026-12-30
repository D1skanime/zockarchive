"""Protected combined conflict inventory with server-side pagination."""

from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException, Request

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.responses.metadata_catalog import CatalogConflictOverviewPage
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog/curation", tags=["metadata-catalog"])


@protected_route(router.get, "/conflict-overview", [Scope.USERS_READ])
def list_conflict_overview(
    request: Request,
    namespace: str,
    kind: (
        Literal[
            "evidence", "provider_collision", "identity_multiplicity", "description"
        ]
        | None
    ) = None,
    provider: str | None = None,
    platform: str | None = None,
    platform_missing: bool = False,
    status: (
        Literal["unknown", "unreviewed", "confirmed", "not_conflict", "conflicted"]
        | None
    ) = None,
    since: datetime | None = None,
    until: datetime | None = None,
    sort: Literal["oldest", "newest", "priority"] = "newest",
    risk: Literal["potential", "unknown"] | None = None,
    cursor: str | None = None,
    limit: int = 50,
) -> CatalogConflictOverviewPage:
    """Filter and merge candidate and recorded conflict facts server-side."""
    _require_curation_enabled(request)
    if (
        not namespace
        or len(namespace) > 120
        or not 1 <= limit <= 100
        or (platform is not None and len(platform) > 120)
        or (platform_missing and platform is not None)
        or (cursor and len(cursor) > 4096)
    ):
        raise HTTPException(status_code=422, detail="invalid conflict filters")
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
        return CatalogConflictOverviewPage(
            **db_metadata_catalog_handler.list_conflict_overview(
                namespace,
                kind,
                provider,
                platform,
                platform_missing,
                status,
                since,
                until,
                sort,
                cursor,
                limit,
                risk=risk,
            )
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
