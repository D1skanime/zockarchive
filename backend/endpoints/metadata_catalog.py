"""Protected operator visibility and explicit catalog generation switching."""

from fastapi import HTTPException, Request

from config import METADATA_CATALOG_CURATION_ENABLED
from decorators.auth import protected_route
from endpoints.responses.metadata_catalog import (
    CatalogDraftCreate,
    CatalogDraftFieldWrite,
    CatalogDraftResponse,
    CatalogGenerationResponse,
)
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog", tags=["metadata-catalog"])


def _generation_response(generation) -> CatalogGenerationResponse:
    return CatalogGenerationResponse(
        id=generation.id,
        state=generation.state.value,
        entry_count=generation.entry_count,
        manifest_digest=generation.manifest_digest,
    )


@protected_route(router.get, "/generations", [Scope.USERS_READ])
def list_catalog_generations(request: Request) -> list[CatalogGenerationResponse]:
    """Show bounded, path-free import status to an administrator."""
    return [
        _generation_response(generation)
        for generation in db_metadata_catalog_handler.list_generations()
    ]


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
