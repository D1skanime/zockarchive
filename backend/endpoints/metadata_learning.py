"""Operator review endpoints for locally learned metadata links."""

from fastapi import HTTPException, Request, status
from pydantic import BaseModel

from decorators.auth import protected_route
from handler.auth.constants import Scope
from handler.auth.dependencies import get_permissions
from handler.metadata.learning import MetadataLearningRepository
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-learning", tags=["metadata-learning"])


class LearningLinkResponse(BaseModel):
    id: int
    platform_id: int
    source_context: str
    provider: str
    provider_id: str
    explanation: str


@protected_route(router.get, "/links", [Scope.ROMS_READ])
def list_links(request: Request) -> list[LearningLinkResponse]:
    """List current manually-confirmed links without exposing event snapshots."""
    permissions = get_permissions(request)
    return [
        LearningLinkResponse(
            id=link.id,
            platform_id=link.platform_id,
            source_context=link.source_context,
            provider=link.provider,
            provider_id=link.provider_id,
            explanation=link.explanation,
        )
        for link in MetadataLearningRepository().active_links()
        if permissions.can_see_platform(link.platform_id)
    ]


@protected_route(router.delete, "/links/{link_id}", [Scope.ROMS_WRITE])
def revoke_link(request: Request, link_id: int) -> None:
    """Revoke one learned link and reproducibly rebuild derived ranking state."""
    repository = MetadataLearningRepository()
    link = next(
        (link for link in repository.active_links() if link.id == link_id), None
    )
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Link not found"
        )
    if not get_permissions(request).can_see_platform(link.platform_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Link not found"
        )
    repository.retract_link(
        idempotency_key=f"operator-retract:{link.event_id}:{request.user.id}",
        event_id=link.event_id,
        actor_id=request.user.id,
    )
