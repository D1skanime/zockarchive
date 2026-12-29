"""Bounded recovery, authority refresh and outbox retention."""

import hashlib
import json

from sqlalchemy import select

from models.intelligence_review import (
    IntelligenceReviewCase,
    IntelligenceReviewGeneration,
)


def prune_projected_outbox(*, limit: int = 200) -> int:
    """Remove old acknowledged diagnostics, retaining aggregate failure counts."""
    from datetime import timedelta

    from sqlalchemy import delete, or_

    from handler.database.base_handler import sync_session
    from models.base import utc_now
    from models.intelligence_review import IntelligenceReviewOutbox

    cutoff_success = utc_now() - timedelta(days=30)
    cutoff_failure = utc_now() - timedelta(days=90)
    with sync_session.begin() as session:
        ids = session.scalars(
            select(IntelligenceReviewOutbox.id)
            .where(
                IntelligenceReviewOutbox.processed.is_(True),
                or_(
                    (IntelligenceReviewOutbox.failure_code.is_(None))
                    & (IntelligenceReviewOutbox.updated_at < cutoff_success),
                    (IntelligenceReviewOutbox.failure_code.is_not(None))
                    & (IntelligenceReviewOutbox.updated_at < cutoff_failure),
                ),
            )
            .order_by(IntelligenceReviewOutbox.id)
            .limit(min(max(limit, 1), 200))
        ).all()
        if ids:
            session.execute(
                delete(IntelligenceReviewOutbox).where(
                    IntelligenceReviewOutbox.id.in_(ids)
                )
            )
        return len(ids)


def recover_failed_enqueues(*, limit: int = 50) -> dict:
    """Recover unchanged checkpoints without acquiring locks on scan items."""
    from sqlalchemy import func

    from handler.database.base_handler import sync_session
    from models.intelligence_review import (
        IntelligenceReviewOutbox,
        IntelligenceReviewRecovery,
    )
    from models.scan_operation import ScanOperationItem

    with sync_session.begin() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        generation = session.scalar(
            select(IntelligenceReviewGeneration)
            .where(IntelligenceReviewGeneration.id == 1)
            .with_for_update(skip_locked=True)
        )
        if generation is None:
            return {"checked": 0, "recovered": 0}
        rows = session.execute(
            select(ScanOperationItem, IntelligenceReviewRecovery)
            .outerjoin(
                IntelligenceReviewRecovery,
                IntelligenceReviewRecovery.scan_item_id == ScanOperationItem.id,
            )
            .where(
                ScanOperationItem.review_enqueue_failed.is_(True),
                ScanOperationItem.review_failure_version
                > func.coalesce(IntelligenceReviewRecovery.failure_version, 0),
            )
            .order_by(ScanOperationItem.id)
            .limit(min(max(limit, 1), 50))
        ).all()
        recovered = 0
        for item, acknowledgement in rows:
            previous = acknowledgement.failure_version if acknowledgement else 0
            version = item.review_failure_version
            delta = max(version - previous, 0)
            facts = item.checkpoint.get("review_facts")
            digest = (
                hashlib.sha256(
                    json.dumps(facts, sort_keys=True).encode("utf-8")
                ).hexdigest()
                if isinstance(facts, dict)
                else None
            )
            rom_id = item.checkpoint.get("rom_id")
            valid = (
                digest is not None
                and digest == item.review_failure_digest
                and item.attempt_id == item.review_failure_attempt
                and isinstance(rom_id, int)
                and item.review_failure_at is not None
            )
            if valid:
                session.add(
                    IntelligenceReviewOutbox(
                        operation_id=item.operation_id,
                        attempt_id=item.attempt_id,
                        mapping_id=item.mapping_id,
                        rom_id=rom_id,
                        facts=facts,
                        observed_at=item.review_failure_at,
                    )
                )
                recovered += 1
            generation.failed_total += delta
            generation.unrecoverable_total += max(delta - int(valid), 0)
            if acknowledgement is None:
                acknowledgement = IntelligenceReviewRecovery(scan_item_id=item.id)
                session.add(acknowledgement)
            acknowledgement.failure_version = version
            acknowledgement.outcome = "recovered" if valid else "unavailable"
        return {"checked": len(rows), "recovered": recovered}


def refresh_authority_batch(*, limit: int = 50) -> dict:
    """Reconcile a bounded case page against authoritative manual evidence."""
    from sqlalchemy import case as sql_case
    from sqlalchemy import func

    from handler.database.base_handler import sync_session
    from models.metadata_learning import (
        MetadataLearningEvent,
        MetadataLearningEventKind,
        MetadataLearningModelState,
    )

    with sync_session.begin() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        generation = session.scalar(
            select(IntelligenceReviewGeneration)
            .where(IntelligenceReviewGeneration.id == 1)
            .with_for_update(skip_locked=True)
        )
        if generation is None:
            return {"checked": 0, "complete": False}
        version = (
            session.scalar(
                select(MetadataLearningModelState.derived_state_version).where(
                    MetadataLearningModelState.scope_key == "global"
                )
            )
            or 0
        )
        if generation.authority_version != version:
            generation.authority_version = version
            generation.authority_cursor = 0
            generation.authority_complete = False
        if generation.authority_complete:
            return {"checked": 0, "complete": True}
        page_limit = min(max(limit, 1), 50)
        cases = session.scalars(
            select(IntelligenceReviewCase)
            .where(IntelligenceReviewCase.id > generation.authority_cursor)
            .order_by(IntelligenceReviewCase.id)
            .limit(page_limit)
        ).all()
        ids = {item.rom_id for item in cases}
        evidence = {}
        if ids:
            evidence = {
                rom_id: (active, withdrawn)
                for rom_id, active, withdrawn in session.execute(
                    select(
                        MetadataLearningEvent.rom_id,
                        func.max(
                            sql_case(
                                (
                                    (
                                        MetadataLearningEvent.kind
                                        == MetadataLearningEventKind.CONFIRM
                                    )
                                    & MetadataLearningEvent.is_active.is_(True),
                                    1,
                                ),
                                else_=0,
                            )
                        ),
                        func.max(
                            sql_case(
                                (
                                    MetadataLearningEvent.kind
                                    == MetadataLearningEventKind.RETRACT,
                                    1,
                                ),
                                else_=0,
                            )
                        ),
                    )
                    .where(MetadataLearningEvent.rom_id.in_(ids))
                    .group_by(MetadataLearningEvent.rom_id)
                )
            }
        for item in cases:
            active, withdrawn = evidence.get(item.rom_id, (0, 0))
            status = (
                "confirmed"
                if active
                else (
                    "revoked"
                    if withdrawn
                    else (
                        "recognized"
                        if item.decision.get("level") == "exact"
                        else "open"
                    )
                )
            )
            if item.status != status:
                item.status = status
                item.revision += 1
                generation.revision += 1
        if cases:
            generation.authority_cursor = cases[-1].id
        current = (
            session.scalar(
                select(MetadataLearningModelState.derived_state_version).where(
                    MetadataLearningModelState.scope_key == "global"
                )
            )
            or 0
        )
        if current != version:
            generation.authority_complete = False
        else:
            generation.authority_complete = len(cases) < page_limit
        return {"checked": len(cases), "complete": generation.authority_complete}


def compact_review_history(*, limit: int = 200) -> int:
    """Drop old diagnostic payloads while retaining counts and idempotency keys."""
    from datetime import timedelta

    from sqlalchemy import and_, exists, or_
    from sqlalchemy.orm import aliased

    from handler.database.base_handler import sync_session
    from models.base import utc_now
    from models.intelligence_review import IntelligenceReviewObservation

    cutoff = utc_now() - timedelta(days=90)
    older = IntelligenceReviewObservation
    newer = aliased(IntelligenceReviewObservation)
    has_newer = exists(
        select(newer.id).where(
            newer.case_id == older.case_id,
            or_(
                newer.observed_at > older.observed_at,
                and_(newer.observed_at == older.observed_at, newer.id > older.id),
            ),
        )
    )
    with sync_session.begin() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        generation = session.scalar(
            select(IntelligenceReviewGeneration)
            .where(IntelligenceReviewGeneration.id == 1)
            .with_for_update(skip_locked=True)
        )
        if generation is None:
            return 0
        rows = session.scalars(
            select(older)
            .where(older.compacted.is_(False), older.observed_at < cutoff, has_newer)
            .order_by(older.observed_at, older.id)
            .limit(min(max(limit, 1), 200))
            .with_for_update(skip_locked=True)
        ).all()
        affected = set()
        for item in rows:
            item.facts = {"details_unavailable": "compacted"}
            item.compacted = True
            affected.add(item.case_id)
        if affected:
            cases = session.scalars(
                select(IntelligenceReviewCase).where(
                    IntelligenceReviewCase.id.in_(affected)
                )
            ).all()
            for item in cases:
                item.revision += 1
            generation.revision += 1
        return len(rows)
