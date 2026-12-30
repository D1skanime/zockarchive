"""Protected, bounded facts about an individual editorial conflict."""

from datetime import datetime
from typing import Literal

from fastapi import HTTPException, Request
from pydantic import BaseModel

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from handler.auth.constants import Scope
from handler.metadata_catalog.editorial_consequence import conflict_facts
from models.user import Role
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog/curation", tags=["metadata-catalog"])


def can_inspect_local(request: Request) -> bool:
    return request.user.role == Role.ADMIN and Scope.ROMS_READ in request.auth.scopes


class CatalogConflictFacts(BaseModel):
    source_key: str
    generation_id: int
    projection_version: int
    revision: int
    catalog_id: str | None
    recorded_member_count: int | None
    comparison_generation_id: int | None
    possible_local_link: bool | None
    can_analyze_local: bool
    source_updated_at: datetime
    calculated_at: datetime
    downstream_reach: Literal["unknown"]


@protected_route(router.get, "/conflict-facts", [Scope.USERS_READ])
def get_conflict_facts(
    request: Request, namespace: str, source_key: str
) -> CatalogConflictFacts:
    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")
    try:
        allowed = can_inspect_local(request)
        return CatalogConflictFacts(
            **conflict_facts(namespace, source_key, allowed), can_analyze_local=allowed
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail="conflict not found") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail="invalid conflict key") from error


class CatalogWithdrawalPreview(BaseModel):
    evidence_key: str
    catalog_id: str
    generation_id: int
    projection_version: int
    revision: int
    possible_local_link: bool | None
    current_projection_effect: Literal["unknown"]
    immediate_change: Literal["none"]
    recipient_change: Literal["requires_package_activation"]
    downstream_reach: Literal["unknown"]
    calculated_at: datetime


@protected_route(router.get, "/withdrawal-preview", [Scope.USERS_READ])
def get_withdrawal_preview(
    request: Request, namespace: str, evidence_key: str
) -> CatalogWithdrawalPreview:
    from handler.metadata_catalog.editorial_withdrawal_preview import withdrawal_preview

    _require_curation_enabled(request)
    if not namespace or len(namespace) > 120:
        raise HTTPException(status_code=422, detail="invalid namespace")
    try:
        return CatalogWithdrawalPreview(
            **withdrawal_preview(namespace, evidence_key, can_inspect_local(request))
        )
    except LookupError as error:
        raise HTTPException(
            status_code=404, detail="active evidence not found"
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail="invalid evidence key") from error
