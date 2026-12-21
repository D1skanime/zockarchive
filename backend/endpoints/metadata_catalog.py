"""Protected operator visibility and explicit catalog generation switching."""

from fastapi import HTTPException, Request, status
from pydantic import BaseModel

from decorators.auth import protected_route
from handler.auth.constants import Scope
from handler.database import db_metadata_catalog_handler
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog", tags=["metadata-catalog"])


class CatalogGenerationResponse(BaseModel):
    id: int
    state: str
    entry_count: int
    manifest_digest: str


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
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except ValueError as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error


@protected_route(
    router.post, "/generations/{generation_id}/rollback", [Scope.USERS_WRITE]
)
def rollback_catalog_generation(
    request: Request, generation_id: int
) -> CatalogGenerationResponse:
    """Explicitly select a verified prior generation without touching local links."""
    return activate_catalog_generation(request, generation_id)
