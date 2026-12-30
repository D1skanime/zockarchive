"""Protected operator visibility and explicit catalog generation switching."""

from fastapi import HTTPException, Request
from rq.exceptions import NoSuchJobError
from rq.job import Job
from sqlalchemy.exc import IntegrityError

from config import (
    METADATA_CATALOG_CURATION_ENABLED,
    METADATA_CATALOG_CURATION_OWNER_USERNAME,
)
from decorators.auth import protected_route
from endpoints.responses.metadata_catalog import (
    CatalogCommunityEvidenceResponse,
    CatalogCurationStatusResponse,
    CatalogDraftCreate,
    CatalogDraftFieldResponse,
    CatalogDraftFieldWrite,
    CatalogDraftPreviewResponse,
    CatalogDraftProposalResponse,
    CatalogExportResponse,
    CatalogGenerationResponse,
    CatalogImportJobResponse,
    CatalogLinkDecision,
    CatalogPackageImport,
)
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from handler.metadata_catalog.import_jobs import create_import_job
from handler.redis_handler import low_prio_queue
from models.metadata_catalog import CatalogLinkState
from models.user import Role
from tasks.manual.import_metadata_catalog import import_metadata_catalog_task
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog", tags=["metadata-catalog"])


def _generation_response(generation) -> CatalogGenerationResponse:
    release = db_metadata_catalog_handler.get_release(generation.release_id)
    return CatalogGenerationResponse(
        id=generation.id,
        state=generation.state.value,
        entry_count=generation.entry_count,
        manifest_digest=generation.manifest_digest,
        namespace=release.namespace,
        trust_level=release.trust_level.value,
        source_label=release.source_label,
    )


@protected_route(router.get, "/generations", [Scope.USERS_READ])
def list_catalog_generations(request: Request) -> list[CatalogGenerationResponse]:
    """Show bounded, path-free import status to an administrator."""
    return [
        _generation_response(generation)
        for generation in db_metadata_catalog_handler.list_generations()
    ]


@protected_route(router.post, "/packages", [Scope.USERS_WRITE], status_code=202)
def stage_catalog_package(
    request: Request, payload: CatalogPackageImport
) -> CatalogImportJobResponse:
    """Queue bounded owned staging without delaying an administrator request."""
    import_id = create_import_job(payload.model_dump())
    job = low_prio_queue.enqueue(
        import_metadata_catalog_task.run,
        kwargs={"import_id": import_id},
        job_timeout=import_metadata_catalog_task.timeout,
        meta={"task_name": import_metadata_catalog_task.title, "state": "queued"},
    )
    return CatalogImportJobResponse(job_id=job.id, state="queued")


@protected_route(router.get, "/packages/{job_id}", [Scope.USERS_READ])
def get_catalog_package_job(request: Request, job_id: str) -> CatalogImportJobResponse:
    """Expose RQ state without returning a package or owned staging location."""
    try:
        job = Job.fetch(job_id, connection=low_prio_queue.connection)
    except NoSuchJobError as error:
        raise HTTPException(
            status_code=404, detail="catalog import job not found"
        ) from error
    metadata = job.meta
    return CatalogImportJobResponse(
        job_id=job.id,
        state=str(metadata.get("state", job.get_status())),
        generation_id=metadata.get("generation_id"),
        error=metadata.get("error"),
    )


@protected_route(router.put, "/links", [Scope.USERS_WRITE])
def decide_catalog_link(request: Request, payload: CatalogLinkDecision) -> None:
    """Keep a deliberate local decision ahead of later scans and package updates."""
    try:
        db_metadata_catalog_handler.decide_local_link(
            **payload.model_dump(exclude={"state"}),
            state=CatalogLinkState(payload.state),
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@protected_route(
    router.post, "/generations/{generation_id}/activate", [Scope.USERS_WRITE]
)
def activate_catalog_generation(
    request: Request, generation_id: int
) -> CatalogGenerationResponse:
    """Atomically activate a complete verified generation."""
    try:
        response = _generation_response(
            db_metadata_catalog_handler.activate(
                generation_id, actor_id=request.user.id
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    _schedule_editorial_indexes_after_switch(request, response.namespace)
    return response


@protected_route(
    router.post, "/generations/{generation_id}/rollback", [Scope.USERS_WRITE]
)
def rollback_catalog_generation(
    request: Request, generation_id: int
) -> CatalogGenerationResponse:
    """Explicitly select a verified prior generation without touching local links."""
    try:
        response = _generation_response(
            db_metadata_catalog_handler.rollback(
                generation_id, actor_id=request.user.id
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    _schedule_editorial_indexes_after_switch(request, response.namespace)
    return response


def _can_curate(request: Request) -> bool:
    """Keep publisher draft access configurable without embedding an account ID."""
    return METADATA_CATALOG_CURATION_ENABLED and (
        not METADATA_CATALOG_CURATION_OWNER_USERNAME
        or request.user.username == METADATA_CATALOG_CURATION_OWNER_USERNAME
    )


def _require_curation_enabled(request: Request) -> None:
    if not METADATA_CATALOG_CURATION_ENABLED:
        raise HTTPException(status_code=404, detail="catalog curation is disabled")
    if not _can_curate(request):
        raise HTTPException(status_code=403, detail="catalog curation is restricted")


@protected_route(router.get, "/curation/status", [Scope.USERS_READ])
def get_curation_status(request: Request) -> CatalogCurationStatusResponse:
    """Let the settings UI hide controls which this installation cannot use."""
    return CatalogCurationStatusResponse(
        enabled=METADATA_CATALOG_CURATION_ENABLED,
        can_curate=_can_curate(request),
        owner_restricted=bool(METADATA_CATALOG_CURATION_OWNER_USERNAME),
        can_publish=(
            _can_curate(request)
            and bool(METADATA_CATALOG_CURATION_OWNER_USERNAME)
            and request.user.role == Role.ADMIN
            and request.user.username == METADATA_CATALOG_CURATION_OWNER_USERNAME
            and Scope.USERS_WRITE in request.auth.scopes
        ),
    )


def _draft_response(draft) -> CatalogDraftPreviewResponse:
    fields = db_metadata_catalog_handler.list_draft_fields(draft.id)
    return CatalogDraftPreviewResponse(
        id=draft.id,
        namespace=draft.namespace,
        catalog_id=draft.catalog_id,
        status=draft.status,
        source_label=draft.source_label,
        exportable_fields=db_metadata_catalog_handler.count_exportable_fields(draft.id),
        fields=[
            CatalogDraftFieldResponse(
                field=field.field,
                locale=field.locale,
                value=field.value,
                provenance=field.provenance,
                rights_confirmed=field.rights_confirmed,
                public_context_confirmed=field.public_context_confirmed,
                revision=field.revision,
                review_status=field.review_status,
            )
            for field in fields
        ],
    )


@protected_route(router.post, "/curation/drafts", [Scope.USERS_WRITE])
def create_catalog_draft(
    request: Request, payload: CatalogDraftCreate
) -> CatalogDraftPreviewResponse:
    """Select one local target for private curation, when the deployment enables it."""
    _require_curation_enabled(request)
    try:
        return _draft_response(
            db_metadata_catalog_handler.create_draft(**payload.model_dump())
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@protected_route(router.put, "/curation/drafts/{draft_id}/fields", [Scope.USERS_WRITE])
def write_catalog_draft_field(
    request: Request, draft_id: int, payload: CatalogDraftFieldWrite
) -> CatalogDraftPreviewResponse:
    """Record a field and its publication evidence without altering local metadata."""
    _require_curation_enabled(request)
    try:
        return _draft_response(
            db_metadata_catalog_handler.write_draft_field(
                draft_id, actor_id=request.user.id, **payload.model_dump()
            )
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except IntegrityError:
        raise HTTPException(
            status_code=409, detail="catalog_revision_changed"
        ) from None
    except ValueError as error:
        if str(error) == "catalog_revision_changed":
            raise HTTPException(status_code=409, detail=str(error)) from error
        raise HTTPException(status_code=422, detail=str(error)) from error


@protected_route(
    router.get, "/curation/drafts/{draft_id}/proposals", [Scope.USERS_READ]
)
def list_catalog_draft_proposals(
    request: Request, draft_id: int
) -> CatalogDraftProposalResponse:
    """Show private, path-free proposals before an operator releases a field."""
    _require_curation_enabled(request)
    try:
        return CatalogDraftProposalResponse(
            fields=db_metadata_catalog_handler.list_draft_proposals(draft_id)
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@protected_route(router.post, "/curation/drafts/{draft_id}/export", [Scope.USERS_WRITE])
def export_catalog_draft(
    request: Request,
    draft_id: int,
    release_id: str,
    release_sequence: int,
) -> CatalogExportResponse:
    """Export reviewed data only, without promoting it to an official release."""
    _require_curation_enabled(request)
    try:
        package = db_metadata_catalog_handler.export_draft(
            draft_id,
            release_id=release_id,
            release_sequence=release_sequence,
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return CatalogExportResponse(
        manifest=package.manifest.decode("utf-8"),
        shards={
            name: content.decode("utf-8") for name, content in package.shards.items()
        },
    )


@protected_route(
    router.get,
    "/generations/{generation_id}/community-evidence",
    [Scope.USERS_READ],
)
def list_catalog_community_evidence(
    request: Request, generation_id: int
) -> list[CatalogCommunityEvidenceResponse]:
    """List review-safe evidence rows for an explicit local withdrawal decision."""
    try:
        return [
            CatalogCommunityEvidenceResponse(**item)
            for item in db_metadata_catalog_handler.list_generation_community_evidence(
                generation_id
            )
        ]
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@protected_route(
    router.post,
    "/generations/{generation_id}/community-evidence/{evidence_key}/withdrawal/export",
    [Scope.USERS_WRITE],
)
def export_catalog_community_withdrawal(
    request: Request, generation_id: int, evidence_key: str
) -> CatalogExportResponse:
    """Build a local delta withdrawal package without importing or activating it."""
    try:
        package = db_metadata_catalog_handler.export_community_withdrawal(
            generation_id, evidence_key
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return CatalogExportResponse(
        manifest=package.manifest.decode("utf-8"),
        shards={
            name: content.decode("utf-8") for name, content in package.shards.items()
        },
    )


def _schedule_editorial_indexes_after_switch(request: Request, namespace: str) -> None:
    """A queue outage must not undo an already committed generation switch."""
    if not _can_curate(request):
        return
    try:
        from endpoints.metadata_catalog_editorial import _schedule_coverage

        _schedule_coverage(namespace)
    except Exception:
        from logger.logger import log

        log.warning(
            "Catalog coverage scheduling failed; it can be retried from curation"
        )
    try:
        from endpoints.metadata_catalog_editorial import _schedule_title_index

        _schedule_title_index(namespace)
    except Exception:
        from logger.logger import log

        log.warning("Catalog title indexing failed; it can be retried from curation")
    try:
        from endpoints.metadata_catalog_identity_conflicts import (
            _schedule_identity_conflicts,
        )

        _schedule_identity_conflicts(namespace)
    except Exception:
        from logger.logger import log

        log.warning("Catalog identity indexing failed; it can be retried from curation")
