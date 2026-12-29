"""Fail-closed authority and permission checks for review selections."""

import hashlib
import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from handler.auth.permissions import ResolvedPermissions
from models.intelligence_review import (
    IntelligenceReviewGeneration,
    IntelligenceReviewOutbox,
)
from models.metadata_learning import MetadataLearningModelState


class SelectionChanged(Exception):
    """The snapshot can no longer be safely used."""


def permission_digest(perms: ResolvedPermissions) -> str:
    payload = {
        "actor": perms.user_id,
        "admin": perms.is_admin,
        "grants": sorted(
            (g.entity.value, g.action.value, g.own_only) for g in perms.grants
        ),
        "platforms": sorted(perms.hidden_platform_ids),
        "roms": sorted(perms.hidden_rom_ids),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def snapshot(session: Session) -> tuple[IntelligenceReviewGeneration, int, int]:
    """Lock only the projection generation, never scanner-owned rows."""
    generation = session.scalar(
        select(IntelligenceReviewGeneration)
        .where(IntelligenceReviewGeneration.id == 1)
        .with_for_update()
    )
    authority = (
        session.scalar(
            select(MetadataLearningModelState.derived_state_version).where(
                MetadataLearningModelState.scope_key == "global"
            )
        )
        or 0
    )
    if generation is None:
        raise SelectionChanged("projection_not_current")
    watermark = session.scalar(select(func.max(IntelligenceReviewOutbox.id))) or 0
    return generation, authority, watermark


def check_snapshot(session: Session, selection, perms: ResolvedPermissions):
    generation, _, _ = snapshot(session)
    if permission_digest(perms) != selection.permission_digest:
        raise SelectionChanged("permission_changed")
    from handler.metadata.learning.review_selection_scope import check_scope

    check_scope(session, selection, perms)
    return generation
