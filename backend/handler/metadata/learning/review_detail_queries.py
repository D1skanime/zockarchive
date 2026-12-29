"""Bounded detail and history reads for the intelligence review queue."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.auth.permissions import ResolvedPermissions
from handler.metadata.learning.review_queries import _base, _row, _visible
from models.intelligence_review import (
    IntelligenceReviewCase,
    IntelligenceReviewObservation,
    IntelligenceReviewObservationDay,
)
from models.metadata_learning import (
    MetadataLearningCandidate,
    MetadataLearningEvent,
    MetadataLearningLink,
)
from models.scan_operation import ScanOperationItem


def _event_map(
    session: Session, values: list[dict], perms: ResolvedPermissions
) -> dict:
    ids = {
        event_id
        for value in values
        for candidate in value.get("candidates", [])
        if isinstance(candidate, dict)
        for event_id in candidate.get("evidence_event_ids", [])
        if isinstance(event_id, int)
    }
    if not ids:
        return {}
    events = session.execute(
        select(
            MetadataLearningEvent.id,
            MetadataLearningEvent.rom_id,
            MetadataLearningEvent.platform_id,
            MetadataLearningEvent.is_active,
            MetadataLearningEvent.source_context,
        ).where(MetadataLearningEvent.id.in_(ids))
    ).all()
    return {
        event.id: event
        for event in events
        if perms.is_admin
        or (
            event.rom_id is not None
            and perms.can_see_rom(event.rom_id, event.platform_id)
        )
    }


def _sanitized_facts(facts: dict, visible: dict, perms: ResolvedPermissions) -> dict:
    result = dict(facts)
    if not perms.is_admin:
        result["reasons"] = None
    candidates = result.get("candidates")
    if not isinstance(candidates, list):
        return result
    safe = []
    for source in candidates:
        if not isinstance(source, dict):
            continue
        candidate = dict(source)
        event_ids = candidate.pop("evidence_event_ids", [])
        refs = [visible[event_id] for event_id in event_ids if event_id in visible]
        if not perms.is_admin and not refs:
            continue
        candidate["evidence"] = [
            {
                "id": event.id,
                "active": event.is_active,
                "rom_id": event.rom_id,
                "platform_id": event.platform_id,
            }
            for event in refs
        ]
        incomplete = not event_ids or len(refs) != len(event_ids)
        candidate["evidence_incomplete"] = incomplete
        candidate["independent_evidence_count"] = (
            None
            if incomplete
            else len({event.source_context for event in refs if event.is_active})
        )
        if not perms.is_admin:
            candidate.pop("rank", None)
            candidate.pop("reasons", None)
        safe.append(candidate)
    result["candidates"] = safe
    if not perms.is_admin:
        result["candidate_count"] = None
        result["ranked_candidate_count"] = None
        result["candidate_details_truncated"] = None
        result["rank_separation"] = None
        target = result.get("target")
        if isinstance(target, dict) and not any(
            c.get("provider") == target.get("provider")
            and c.get("provider_id") == target.get("provider_id")
            for c in safe
        ):
            result["target"] = None
    return result


@begin_session
def get_review_case(*, case_id: int, perms: ResolvedPermissions, limit: int, offset: int, session: Session = None):  # type: ignore
    clauses = _visible(perms) + [IntelligenceReviewCase.id == case_id]
    row = session.execute(_base(clauses)).first()
    if row is None:
        return None
    case, name, file_name, platform_name, custom_name, effective_status = row
    obs = IntelligenceReviewObservation
    total = (
        session.scalar(select(func.count(obs.id)).where(obs.case_id == case.id)) or 0
    )
    history = session.execute(
        select(
            obs.id,
            obs.operation_id,
            obs.observed_at,
            obs.model_version,
            obs.compacted,
            obs.facts["level"].as_string(),
            obs.facts["origin"].as_string(),
            obs.facts["diagnostic_unavailable"].as_string(),
            obs.facts["reasons"],
            obs.attempt_id,
        )
        .where(obs.case_id == case.id)
        .order_by(obs.observed_at.desc(), obs.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    visible = _event_map(session, [case.decision], perms)
    links = session.execute(
        select(
            MetadataLearningLink.id,
            MetadataLearningLink.provider,
            MetadataLearningLink.provider_id,
            MetadataLearningEvent.source_name,
            MetadataLearningCandidate.selected_title,
        )
        .join(
            MetadataLearningEvent,
            MetadataLearningEvent.id == MetadataLearningLink.event_id,
        )
        .outerjoin(
            MetadataLearningCandidate,
            MetadataLearningCandidate.event_id == MetadataLearningEvent.id,
        )
        .where(
            MetadataLearningEvent.rom_id == case.rom_id,
            MetadataLearningEvent.platform_id == case.platform_id,
            MetadataLearningEvent.is_active.is_(True),
            MetadataLearningLink.is_active.is_(True),
        )
        .order_by(MetadataLearningLink.id)
        .limit(51)
    ).all()
    provider_observations = []
    if history:
        rows = session.execute(
            select(ScanOperationItem.provider, ScanOperationItem.checkpoint)
            .where(
                ScanOperationItem.operation_id == history[0].operation_id,
                ScanOperationItem.attempt_id == history[0].attempt_id,
                ScanOperationItem.checkpoint["rom_id"].as_integer() == case.rom_id,
                ScanOperationItem.provider != "",
            )
            .order_by(ScanOperationItem.id.desc())
            .limit(20)
        ).all()
        for provider, checkpoint in rows:
            observation = (
                checkpoint.get("provider_observation")
                if isinstance(checkpoint, dict)
                else None
            )
            if isinstance(observation, dict):
                provider_observations.append(
                    {
                        "provider": provider,
                        "selected": bool(observation.get("selected")),
                        "invoked": bool(observation.get("invoked")),
                        "outcome": observation.get("outcome") or "not_invoked",
                    }
                )
    return {
        "case": _row(
            case, name, file_name, platform_name, custom_name, effective_status, total
        ),
        "decision": _sanitized_facts(case.decision, visible, perms),
        "links": [
            {
                "id": link.id,
                "provider": link.provider,
                "provider_id": link.provider_id,
                "source_name": link.source_name,
                "selected_title": link.selected_title,
            }
            for link in links[:50]
        ],
        "links_truncated": len(links) > 50,
        "provider_observations": provider_observations,
        "history": [
            {
                "id": row.id,
                "operation_id": row.operation_id,
                "observed_at": row.observed_at,
                "model_version": row.model_version,
                "compacted": row.compacted,
                "level": row[5],
                "origin": row[6],
                "diagnostic_unavailable": row[7],
                "reasons": row[8] if perms.is_admin else None,
            }
            for row in history
        ],
        "history_total": total,
        "history_limit": limit,
        "history_offset": offset,
    }


@begin_session
def get_review_days(*, case_id: int, perms: ResolvedPermissions, limit: int, offset: int, session: Session = None):  # type: ignore
    case = IntelligenceReviewCase
    if (
        session.scalar(select(case.id).where(case.id == case_id, *_visible(perms)))
        is None
    ):
        return None
    day = IntelligenceReviewObservationDay
    grouped = (
        select(
            day.observed_day.label("day"),
            day.model_version,
            func.sum(day.count).label("count"),
        )
        .where(day.case_id == case_id)
        .group_by(day.observed_day, day.model_version)
        .subquery()
    )
    total = session.scalar(select(func.count()).select_from(grouped)) or 0
    rows = session.execute(
        select(grouped.c.day, grouped.c.model_version, grouped.c.count)
        .order_by(grouped.c.day.desc(), grouped.c.model_version)
        .offset(offset)
        .limit(limit)
    ).all()
    return {
        "items": [
            {
                "day": row.day,
                "model_version": row.model_version or None,
                "count": row.count,
            }
            for row in rows
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
