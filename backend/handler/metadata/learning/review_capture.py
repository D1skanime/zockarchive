"""Best-effort scan observations for the operator review projection."""

import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.intelligence_review import (
    IntelligenceReviewCase,
    IntelligenceReviewGeneration,
    IntelligenceReviewObservation,
    IntelligenceReviewObservationDay,
)


def _authority_status(session: Session, rom_id: int) -> str:
    from models.metadata_learning import (
        MetadataLearningEvent,
        MetadataLearningEventKind,
    )

    active = session.scalar(
        select(MetadataLearningEvent.id)
        .where(
            MetadataLearningEvent.rom_id == rom_id,
            MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
            MetadataLearningEvent.is_active.is_(True),
        )
        .limit(1)
    )
    if active is not None:
        return "confirmed"
    prior = session.scalar(
        select(MetadataLearningEvent.id)
        .where(
            MetadataLearningEvent.rom_id == rom_id,
            MetadataLearningEvent.kind == MetadataLearningEventKind.RETRACT,
        )
        .limit(1)
    )
    return "revoked" if prior is not None else "open"


def _refresh_authority(session: Session, rom_id: int) -> None:
    generation = session.scalar(
        select(IntelligenceReviewGeneration)
        .where(IntelligenceReviewGeneration.id == 1)
        .with_for_update(skip_locked=True)
    )
    if generation is None:
        raise RuntimeError("review generation missing or locked")
    status = _authority_status(session, rom_id)
    cases = session.scalars(
        select(IntelligenceReviewCase).where(IntelligenceReviewCase.rom_id == rom_id)
    ).all()
    for case in cases:
        if case.status != status:
            case.status = status
            case.revision += 1
            generation.revision += 1


def record_review_observation(
    *,
    operation_id: str,
    attempt_id: str,
    observed_at: datetime,
    outbox_id: int,
    mapping_id: int,
    rom_id: int,
    platform_id: int,
    facts: dict,
    session: Session,
):
    """Serialize projection changes while leaving the scan transaction independent."""
    generation = session.scalar(
        select(IntelligenceReviewGeneration)
        .where(IntelligenceReviewGeneration.id == 1)
        .with_for_update(skip_locked=True)
    )
    if generation is None:
        raise RuntimeError("review generation missing")
    facts_digest = hashlib.sha256(
        json.dumps(facts, sort_keys=True).encode("utf-8")
    ).hexdigest()
    case = session.scalar(
        select(IntelligenceReviewCase).where(
            IntelligenceReviewCase.mapping_id == mapping_id,
            IntelligenceReviewCase.rom_id == rom_id,
        )
    )
    if case is None and facts.get("level") == "exact":
        return
    if case is None:
        case = IntelligenceReviewCase(
            mapping_id=mapping_id,
            rom_id=rom_id,
            platform_id=platform_id,
            status=_authority_status(session, rom_id),
            revision=1,
            decision=facts,
            model_version=facts.get("model_version"),
            last_observed_at=observed_at,
            last_outbox_id=outbox_id,
        )
        session.add(case)
        session.flush()
    else:
        existing = session.scalar(
            select(IntelligenceReviewObservation.id).where(
                IntelligenceReviewObservation.case_id == case.id,
                IntelligenceReviewObservation.operation_id == operation_id,
                IntelligenceReviewObservation.attempt_id == attempt_id,
                IntelligenceReviewObservation.facts_digest == facts_digest,
            )
        )
        if existing is not None:
            return
        case.revision += 1
        old_time = case.last_observed_at
        if old_time.tzinfo is None:
            old_time = old_time.replace(tzinfo=timezone.utc)
        new_time = observed_at
        if new_time.tzinfo is None:
            new_time = new_time.replace(tzinfo=timezone.utc)
        if (new_time, outbox_id) > (old_time, case.last_outbox_id):
            case.decision = facts
            authority_status = _authority_status(session, rom_id)
            case.status = (
                "recognized"
                if facts.get("level") == "exact" and authority_status == "open"
                else authority_status
            )
            case.model_version = facts.get("model_version")
            case.last_observed_at = observed_at
            case.last_outbox_id = outbox_id
    group_facts = {
        "origin": facts.get("origin"),
        "reasons": facts.get("reasons", []),
        "candidate_state": (
            "unavailable"
            if "candidate_count" not in facts
            else "candidate" if facts["candidate_count"] else "no_candidate"
        ),
        "diagnostic_unavailable": facts.get("diagnostic_unavailable"),
    }
    group_digest = hashlib.sha256(
        json.dumps(group_facts, sort_keys=True).encode("utf-8")
    ).hexdigest()
    day = observed_at.date()
    version = facts.get("model_version") or ""
    summary = session.scalar(
        select(IntelligenceReviewObservationDay).where(
            IntelligenceReviewObservationDay.case_id == case.id,
            IntelligenceReviewObservationDay.observed_day == day,
            IntelligenceReviewObservationDay.model_version == version,
            IntelligenceReviewObservationDay.group_digest == group_digest,
        )
    )
    if summary is None:
        summary = IntelligenceReviewObservationDay(
            case_id=case.id,
            observed_day=day,
            model_version=version,
            group_digest=group_digest,
            group_facts=group_facts,
            count=0,
        )
        session.add(summary)
    summary.count += 1
    session.add(
        IntelligenceReviewObservation(
            case_id=case.id,
            operation_id=operation_id,
            attempt_id=attempt_id,
            observed_at=observed_at,
            facts_digest=facts_digest,
            model_version=facts.get("model_version"),
            facts=facts,
        )
    )
    generation.revision += 1


def project_pending_reviews_in_session(*, limit: int, session: Session) -> dict:
    """Project a finite backlog; acknowledgement and case updates commit together."""
    from models.intelligence_review import IntelligenceReviewOutbox
    from models.rom import Rom
    from models.storage import PlatformStorageMapping

    rows = session.scalars(
        select(IntelligenceReviewOutbox)
        .where(IntelligenceReviewOutbox.processed.is_(False))
        .order_by(IntelligenceReviewOutbox.id)
        .limit(min(max(limit, 1), 50))
        .with_for_update(skip_locked=True)
    ).all()
    generation = session.scalar(
        select(IntelligenceReviewGeneration)
        .where(IntelligenceReviewGeneration.id == 1)
        .with_for_update(skip_locked=True)
    )
    if generation is None:
        raise RuntimeError("review generation missing or locked")
    projected = 0
    for item in rows:
        if not isinstance(item.facts, dict):
            item.failure_code = "invalid_facts"
            item.processed = True
            generation.failed_total += 1
            continue
        if item.facts.get("kind") == "authority_changed":
            _refresh_authority(session, item.rom_id)
            item.processed = True
            projected += 1
            continue
        mapping = session.get(PlatformStorageMapping, item.mapping_id)
        rom = session.get(Rom, item.rom_id)
        if not isinstance(item.facts, dict) or mapping is None or rom is None:
            item.failure_code = "source_unavailable"
            item.processed = True
            generation.failed_total += 1
            continue
        if rom.platform_id != mapping.platform_id:
            item.failure_code = "identity_mismatch"
            item.processed = True
            generation.failed_total += 1
            continue
        record_review_observation(
            operation_id=item.operation_id,
            attempt_id=item.attempt_id,
            observed_at=item.observed_at,
            outbox_id=item.id,
            mapping_id=item.mapping_id,
            rom_id=item.rom_id,
            platform_id=mapping.platform_id,
            facts=item.facts,
            session=session,
        )
        item.processed = True
        projected += 1
    generation.processed_total += len(rows)
    return {"processed": len(rows), "projected": projected}


def project_pending_reviews(*, limit: int = 50) -> dict:
    """Keep projection writes outside the scanner's owned-writer domain."""
    from handler.database.base_handler import sync_session

    with sync_session.begin() as session:
        # READ COMMITTED avoids holding InnoDB next-key locks over new outbox rows.
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        return project_pending_reviews_in_session(limit=limit, session=session)
