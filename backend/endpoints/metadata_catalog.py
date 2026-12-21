"""Protected operator visibility and explicit catalog generation switching."""

from fastapi import HTTPException, Request

from config import (
    METADATA_CATALOG_CURATION_ENABLED,
    METADATA_CATALOG_TRUSTED_PUBLIC_KEY,
)
from decorators.auth import protected_route
from endpoints.responses.metadata_catalog import (
    CatalogDraftCreate,
    CatalogDraftFieldWrite,
    CatalogDraftResponse,
    CatalogExportResponse,
    CatalogGenerationResponse,
    CatalogLinkDecision,
    CatalogPackageImport,
)
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from models.metadata_catalog import CatalogLinkState, CatalogTrustLevel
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


@protected_route(router.post, "/packages", [Scope.USERS_WRITE])
def stage_catalog_package(
    request: Request, payload: CatalogPackageImport
) -> CatalogGenerationResponse:
    """Validate and stage a local package without changing active generation."""
    try:
        generation = db_metadata_catalog_handler.stage_package(
            manifest=payload.manifest.encode("utf-8"),
            shards={
                name: content.encode("utf-8")
                for name, content in payload.shards.items()
            },
            source_label=payload.source_label,
            trust_level=CatalogTrustLevel(payload.trust_level),
            signature=payload.signature,
            trusted_public_key=METADATA_CATALOG_TRUSTED_PUBLIC_KEY,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return _generation_response(generation)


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
        return _generation_response(db_metadata_catalog_handler.activate(generation_id))
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@protected_route(
    router.post, "/generations/{generation_id}/rollback", [Scope.USERS_WRITE]
)
def rollback_catalog_generation(
    request: Request, generation_id: int
) -> CatalogGenerationResponse:
    """Explicitly select a verified prior generation without touching local links."""
    return activate_catalog_generation(request, generation_id)


def _require_curation_enabled() -> None:
    if not METADATA_CATALOG_CURATION_ENABLED:
        raise HTTPException(status_code=404, detail="catalog curation is disabled")


def _draft_response(draft) -> CatalogDraftResponse:
    return CatalogDraftResponse(
        id=draft.id,
        namespace=draft.namespace,
        catalog_id=draft.catalog_id,
        status=draft.status,
        source_label=draft.source_label,
        exportable_fields=db_metadata_catalog_handler.count_exportable_fields(draft.id),
    )


@protected_route(router.post, "/curation/drafts", [Scope.USERS_WRITE])
def create_catalog_draft(
    request: Request, payload: CatalogDraftCreate
) -> CatalogDraftResponse:
    """Select one local target for private curation, when the deployment enables it."""
    _require_curation_enabled()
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
) -> CatalogDraftResponse:
    """Record a field and its publication evidence without altering local metadata."""
    _require_curation_enabled()
    try:
        return _draft_response(
            db_metadata_catalog_handler.write_draft_field(
                draft_id, **payload.model_dump()
            )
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
    _require_curation_enabled()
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
