"""Operator review endpoints for locally learned metadata links."""

from typing import Annotated

from fastapi import HTTPException, Query, Request, status
from pydantic import BaseModel

from decorators.auth import protected_route
from handler.auth.constants import Scope
from handler.auth.dependencies import get_permissions
from handler.metadata.learning import MetadataLearningRepository
from handler.metadata.learning.repository import learning_link_reason
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-learning", tags=["metadata-learning"])


class LearningLinkResponse(BaseModel):
    id: int
    platform_id: int
    source_context: str
    provider: str
    provider_id: str
    reason: str


class LearningLinksPageResponse(BaseModel):
    items: list[LearningLinkResponse]
    total: int
    limit: int
    offset: int


@protected_route(router.get, "/links", [Scope.ROMS_READ])
def list_links(
    request: Request,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> LearningLinksPageResponse:
    """List visible, revocable links through a bounded operator review page."""
    permissions = get_permissions(request)
    page = MetadataLearningRepository().active_links(
        limit=limit,
        offset=offset,
        hidden_platform_ids=permissions.hidden_platform_ids,
        hidden_rom_ids=permissions.hidden_rom_ids,
        is_admin=permissions.is_admin,
    )
    visible_links = [
        LearningLinkResponse(
            id=link.id,
            platform_id=link.platform_id,
            source_context=link.source_context,
            provider=link.provider,
            provider_id=link.provider_id,
            reason=learning_link_reason(link.explanation),
        )
        for link in page.items
        if permissions.can_see_rom(link.source_rom_id, link.platform_id)
    ]
    return LearningLinksPageResponse(
        items=visible_links,
        total=page.total,
        limit=limit,
        offset=offset,
    )


@protected_route(router.delete, "/links/{link_id}", [Scope.ROMS_WRITE])
def revoke_link(request: Request, link_id: int) -> None:
    """Revoke one learned link and reproducibly rebuild derived ranking state."""
    repository = MetadataLearningRepository()
    link = repository.active_link(link_id)
    if link is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Link not found"
        )
    if not get_permissions(request).can_see_rom(link.source_rom_id, link.platform_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Link not found"
        )
    repository.retract_link(
        idempotency_key=f"operator-retract:{link.event_id}:{request.user.id}",
        event_id=link.event_id,
        actor_id=request.user.id,
    )
