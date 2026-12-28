"""Fail-closed authority and permission checks for review selections."""

import hashlib
import json

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from handler.auth.permissions import ResolvedPermissions
from models.intelligence_review import (
    IntelligenceReviewGeneration,
    IntelligenceReviewOutbox,
    IntelligenceReviewRecovery,
)
from models.metadata_learning import MetadataLearningModelState
from models.scan_operation import ScanOperationItem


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
    pending = session.scalar(
        select(exists().where(IntelligenceReviewOutbox.processed.is_(False)))
    )
    recovery_pending = session.scalar(
        select(
            exists(
                select(ScanOperationItem.id)
                .outerjoin(
                    IntelligenceReviewRecovery,
                    IntelligenceReviewRecovery.scan_item_id == ScanOperationItem.id,
                )
                .where(
                    ScanOperationItem.review_enqueue_failed.is_(True),
                    ScanOperationItem.review_failure_version
                    > func.coalesce(IntelligenceReviewRecovery.failure_version, 0),
                )
            )
        )
    )
    if (
        generation is None
        or not generation.authority_complete
        or generation.authority_version != authority
        or pending
        or recovery_pending
    ):
        raise SelectionChanged("projection_not_current")
    watermark = session.scalar(select(func.max(IntelligenceReviewOutbox.id))) or 0
    return generation, authority, watermark


def check_snapshot(session: Session, selection, perms: ResolvedPermissions):
    generation, authority, watermark = snapshot(session)
    if (
        generation.revision != selection.generation_revision
        or authority != selection.authority_version
        or watermark != selection.outbox_watermark
        or permission_digest(perms) != selection.permission_digest
    ):
        raise SelectionChanged("selection_changed")
    return generation
