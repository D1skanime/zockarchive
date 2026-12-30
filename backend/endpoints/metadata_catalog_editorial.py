"""Bounded, protected community catalog search and coverage endpoints."""

from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException, Request

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.responses.metadata_catalog import (
    CatalogConflictPage,
    CatalogCoverageResponse,
    CatalogEntryDetail,
    CatalogIdentifierPage,
    CatalogIdentityHistory,
    CatalogSearchResponse,
    CatalogTextPage,
    CatalogTitleIndexResponse,
)
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.coverage import build_coverage
from handler.metadata_catalog.title_index import build_title_index
from handler.redis_handler import low_prio_queue
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog", tags=["metadata-catalog"])


@protected_route(router.get, "/curation/catalog", [Scope.USERS_READ])
def search_curation_catalog(
    request: Request,
    namespace: str,
    query: str | None = None,
    platform: str | None = None,
    platform_missing: bool = False,
    provider: str | None = None,
    contribution_status: (
        Literal[
            "draft",
            "in_review",
            "approved",
            "revision_requested",
            "rejected",
            "withdrawn",
            "conflicted",
        ]
        | None
    ) = None,
    locale: str | None = None,
    missing: bool | None = None,
    sort: Literal["id_asc", "id_desc"] = "id_asc",
    cursor: str | None = None,
    limit: int = 50,
) -> CatalogSearchResponse:
    """Search only the active catalog in an explicitly enabled editorial instance."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid catalog search bounds")
    if (
        (query and len(query) > 255)
        or (platform and len(platform) > 120)
        or (provider and len(provider) > 120)
        or (locale and len(locale) > 35)
    ):
        raise HTTPException(status_code=422, detail="invalid catalog filter")
    if missing is not None and not locale:
        raise HTTPException(status_code=422, detail="locale required for text presence")
    if platform_missing and platform is not None:
        raise HTTPException(status_code=422, detail="conflicting platform filters")
    if locale and missing is None:
        raise HTTPException(
            status_code=422, detail="text presence required with locale"
        )
    if locale is not None:
        try:
            locale = normalize_locale(locale)
        except ValueError as error:
            raise HTTPException(status_code=422, detail="invalid locale") from error
    if cursor and len(cursor) > 4096:
        raise HTTPException(status_code=422, detail="invalid catalog cursor")
    try:
        return CatalogSearchResponse(
            **db_metadata_catalog_handler.search_catalog_entries(
                namespace=namespace,
                query=query,
                platform=platform,
                platform_missing=platform_missing,
                provider=provider,
                contribution_status=contribution_status,
                locale=locale,
                missing=missing,
                sort=sort,
                cursor=cursor,
                limit=limit,
            )
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/curation/coverage", [Scope.USERS_READ])
def get_curation_coverage(
    request: Request,
    namespace: str,
    after_id: int = 0,
    generation_id: int | None = None,
    limit: int = 50,
) -> CatalogCoverageResponse:
    """Return only a completed generation's prepared description counts."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120 or after_id < 0 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid coverage bounds")
    if after_id and generation_id is None:
        raise HTTPException(
            status_code=422, detail="generation required for pagination"
        )
    try:
        return CatalogCoverageResponse(
            **db_metadata_catalog_handler.get_catalog_coverage(
                namespace, after_id, limit, generation_id
            )
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.post, "/curation/coverage", [Scope.USERS_WRITE], status_code=202
)
def prepare_curation_coverage(
    request: Request, namespace: str
) -> CatalogCoverageResponse:
    """Schedule a resumable low-priority build for the active catalog generation."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")
    try:
        generation_id = _schedule_coverage(namespace)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="coverage queue unavailable"
        ) from error
    try:
        return CatalogCoverageResponse(
            **db_metadata_catalog_handler.get_catalog_coverage(
                namespace, 0, 50, generation_id
            )
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


def _schedule_coverage(namespace: str) -> int:
    generation_id, state = db_metadata_catalog_handler.prepare_catalog_coverage(
        namespace
    )
    try:
        _enqueue_coverage_if_needed(generation_id, state)
    except Exception:
        db_metadata_catalog_handler.fail_catalog_coverage_enqueue(generation_id)
        raise
    return generation_id


def _enqueue_coverage_if_needed(generation_id: int, state: str) -> None:
    if state != "ready":
        job_id = f"za-catalog-coverage-{generation_id}"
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
                build_coverage,
                args=(generation_id,),
                timeout=3600,
                job_id=job_id,
                unique=True,
            )


@protected_route(router.get, "/curation/title-index", [Scope.USERS_READ])
def get_curation_title_index(
    request: Request, namespace: str
) -> CatalogTitleIndexResponse:
    """Return the prepared title-index state for the current generation."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")
    return CatalogTitleIndexResponse(
        **db_metadata_catalog_handler.get_title_index_state(namespace)
    )


def _schedule_title_index(namespace: str) -> None:
    generation_id, state = db_metadata_catalog_handler.prepare_title_index(namespace)
    if state == "ready":
        return
    try:
        job_id = f"za-catalog-title-index-{generation_id}"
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
                build_title_index,
                args=(generation_id,),
                timeout=3600,
                job_id=job_id,
                unique=True,
            )
    except Exception:
        db_metadata_catalog_handler.fail_title_index_enqueue(generation_id)
        raise


@protected_route(
    router.post, "/curation/title-index", [Scope.USERS_WRITE], status_code=202
)
def prepare_curation_title_index(
    request: Request, namespace: str
) -> CatalogTitleIndexResponse:
    """Queue or resume the bounded title index for the active generation."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")
    try:
        _schedule_title_index(namespace)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="title index queue unavailable"
        ) from error
    return CatalogTitleIndexResponse(
        **db_metadata_catalog_handler.get_title_index_state(namespace)
    )


@protected_route(router.get, "/curation/catalog/{catalog_id}", [Scope.USERS_READ])
def get_curation_catalog_entry(
    request: Request, catalog_id: str, namespace: str
) -> CatalogEntryDetail:
    """Return one catalog identity and its bounded provider references."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120 or len(catalog_id) > 64:
        raise HTTPException(status_code=422, detail="invalid catalog identity")
    try:
        return CatalogEntryDetail(
            **db_metadata_catalog_handler.get_catalog_entry_detail(
                namespace, catalog_id
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@protected_route(
    router.get, "/curation/catalog/{catalog_id}/history", [Scope.USERS_READ]
)
def list_curation_catalog_history(
    request: Request,
    catalog_id: str,
    namespace: str,
    after_id: int = 0,
    limit: int = 50,
) -> CatalogIdentityHistory:
    """Read retained decision metadata for one catalog identity."""
    _require_curation_enabled(request)
    if (
        not namespace
        or len(namespace) > 120
        or not catalog_id
        or len(catalog_id) > 64
        or after_id < 0
        or not 1 <= limit <= 100
    ):
        raise HTTPException(status_code=422, detail="invalid history pagination")
    return CatalogIdentityHistory(
        **db_metadata_catalog_handler.list_catalog_identity_history(
            namespace, catalog_id, after_id, limit
        )
    )


@protected_route(
    router.get, "/curation/catalog/{catalog_id}/identifiers", [Scope.USERS_READ]
)
def list_curation_catalog_identifiers(
    request: Request,
    catalog_id: str,
    namespace: str,
    generation_id: int,
    after_id: int = 0,
    limit: int = 50,
) -> CatalogIdentifierPage:
    """Page provider references without loading all identities into the browser."""
    _require_curation_enabled(request)
    if (
        not namespace
        or len(namespace) > 120
        or len(catalog_id) > 64
        or generation_id < 1
        or after_id < 0
        or not 1 <= limit <= 100
    ):
        raise HTTPException(status_code=422, detail="invalid identifier pagination")
    try:
        return CatalogIdentifierPage(
            **db_metadata_catalog_handler.list_catalog_entry_identifiers(
                namespace, catalog_id, generation_id, after_id, limit
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/curation/catalog/{catalog_id}/texts", [Scope.USERS_READ])
def list_curation_catalog_texts(
    request: Request,
    catalog_id: str,
    namespace: str,
    generation_id: int,
    after_id: int = 0,
    limit: int = 10,
) -> CatalogTextPage:
    """Page field provenance and stored locales within the checked generation."""
    _require_curation_enabled(request)
    if (
        not namespace
        or len(namespace) > 120
        or len(catalog_id) > 64
        or generation_id < 1
        or after_id < 0
        or not 1 <= limit <= 10
    ):
        raise HTTPException(status_code=422, detail="invalid text pagination")
    try:
        return CatalogTextPage(
            **db_metadata_catalog_handler.list_catalog_entry_texts(
                namespace, catalog_id, generation_id, after_id, limit
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(router.get, "/curation/conflicts", [Scope.USERS_READ])
def list_curation_conflicts(
    request: Request,
    namespace: str,
    platform: str | None = None,
    provider: str | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    sort: Literal["oldest", "newest"] = "newest",
    cursor: str | None = None,
    limit: int = 50,
) -> CatalogConflictPage:
    """List recorded evidence conflicts; unmeasured impact remains unknown."""
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120 or not 1 <= limit <= 100:
        raise HTTPException(status_code=422, detail="invalid conflict bounds")
    if any(
        value and len(value) > bound
        for value, bound in ((platform, 120), (provider, 120), (cursor, 4096))
    ):
        raise HTTPException(status_code=422, detail="invalid conflict filter")
    if (since is not None and since.utcoffset() is None) or (
        until is not None and until.utcoffset() is None
    ):
        raise HTTPException(status_code=422, detail="conflict dates require a timezone")
    if since is not None:
        since = since.astimezone(UTC)
    if until is not None:
        until = until.astimezone(UTC)
    if since is not None and until is not None:
        try:
            if since >= until:
                raise HTTPException(
                    status_code=422, detail="invalid conflict date range"
                )
        except TypeError as error:
            raise HTTPException(
                status_code=422, detail="date timezones must match"
            ) from error
    try:
        return CatalogConflictPage(
            **db_metadata_catalog_handler.list_catalog_conflicts(
                namespace=namespace,
                platform=platform,
                provider=provider,
                since=since,
                until=until,
                sort=sort,
                cursor=cursor,
                limit=limit,
            )
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
