"""Bounded, visibility-filtered reads for the intelligence review queue."""

from datetime import datetime, time, timezone
from typing import Any

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, defer

from decorators.database import begin_session
from handler.auth.permissions import ResolvedPermissions
from models.intelligence_review import (
    IntelligenceReviewCase,
    IntelligenceReviewCaseEvidence,
    IntelligenceReviewGeneration,
    IntelligenceReviewObservation,
    IntelligenceReviewObservationDay,
    IntelligenceReviewOutbox,
    IntelligenceReviewRecovery,
)
from models.metadata_learning import (
    MetadataLearningEvent,
    MetadataLearningLink,
    MetadataLearningModelState,
)
from models.platform import Platform
from models.rom import Rom
from models.scan_operation import ScanOperation, ScanOperationItem


def _visible(perms: ResolvedPermissions):
    case = IntelligenceReviewCase
    if perms.is_admin:
        return []
    clauses = [case.evidence_complete.is_(True)]
    if perms.hidden_platform_ids:
        clauses.append(case.platform_id.not_in(perms.hidden_platform_ids))
    if perms.hidden_rom_ids:
        clauses.append(case.rom_id.not_in(perms.hidden_rom_ids))
    hidden = [
        MetadataLearningEvent.id.is_(None),
        MetadataLearningEvent.rom_id.is_(None),
    ]
    if perms.hidden_platform_ids:
        hidden.append(MetadataLearningEvent.platform_id.in_(perms.hidden_platform_ids))
    if perms.hidden_rom_ids:
        hidden.append(MetadataLearningEvent.rom_id.in_(perms.hidden_rom_ids))
    invisible_evidence = (
        select(IntelligenceReviewCaseEvidence.id)
        .outerjoin(
            MetadataLearningEvent,
            MetadataLearningEvent.id == IntelligenceReviewCaseEvidence.event_id,
        )
        .where(IntelligenceReviewCaseEvidence.case_id == case.id, or_(*hidden))
    )
    clauses.append(~exists(invisible_evidence))
    return clauses


def _conditions(perms, filters):
    case = IntelligenceReviewCase
    obs = IntelligenceReviewObservation
    clauses = _visible(perms)
    term = filters.get("search", "").strip()
    if term:
        escaped = (
            term.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        clauses.append(
            func.lower(func.coalesce(Rom.name, "")).like(f"%{escaped}%", escape="\\")
            | func.lower(Rom.fs_name).like(f"%{escaped}%", escape="\\")
        )
    if filters.get("platform_id") is not None:
        clauses.append(case.platform_id == filters["platform_id"])
    if filters.get("group"):
        clauses.append(case.problem_group == filters["group"])
    selected_status = filters.get("status")
    if selected_status == "conflict":
        clauses.extend((case.status == "open", case.problem_group == "conflict"))
    elif selected_status == "uncertain":
        clauses.extend((case.status == "open", case.problem_group != "conflict"))
    elif selected_status:
        clauses.append(case.status == selected_status)
    event_filters = [obs.case_id == case.id]
    if filters.get("model_version"):
        event_filters.append(obs.model_version == filters["model_version"])
    if filters.get("start"):
        event_filters.append(
            obs.observed_at
            >= datetime.combine(filters["start"], time.min, timezone.utc)
        )
    if filters.get("end"):
        event_filters.append(
            obs.observed_at <= datetime.combine(filters["end"], time.max, timezone.utc)
        )
    if filters.get("last_scan"):
        latest = (
            select(ScanOperation.id)
            .where(ScanOperation.state.in_(("completed", "completed-with-warnings")))
            .order_by(ScanOperation.updated_at.desc(), ScanOperation.id.desc())
            .limit(1)
            .scalar_subquery()
        )
        event_filters.append(obs.operation_id == latest)
    if len(event_filters) > 1:
        if filters.get("last_scan"):
            clauses.append(exists(select(obs.id).where(*event_filters)))
        else:
            day = IntelligenceReviewObservationDay
            day_filters = [day.case_id == case.id]
            if filters.get("model_version"):
                day_filters.append(day.model_version == filters["model_version"])
            if filters.get("start"):
                day_filters.append(day.observed_day >= filters["start"])
            if filters.get("end"):
                day_filters.append(day.observed_day <= filters["end"])
            clauses.append(exists(select(day.id).where(*day_filters)))
    return clauses, event_filters


def _base(clauses):
    return (
        select(
            IntelligenceReviewCase,
            Rom.name,
            Rom.fs_name,
            Platform.name,
            Platform.custom_name,
        )
        .join(Rom, Rom.id == IntelligenceReviewCase.rom_id)
        .join(Platform, Platform.id == IntelligenceReviewCase.platform_id)
        .where(*clauses)
    )


def _row(
    case, rom_name, file_name, platform_name, custom_name, count: int
) -> dict[str, Any]:
    return {
        "id": case.id,
        "rom_id": case.rom_id,
        "platform_id": case.platform_id,
        "platform_name": custom_name or platform_name,
        "name": rom_name or file_name,
        "file_name": file_name,
        "status": case.status,
        "problem_group": case.problem_group,
        "candidate_state": case.candidate_state,
        "priority": case.priority,
        "priority_reason": case.problem_group,
        "reserved": case.reserved_by_selection is not None,
        "model_version": case.model_version,
        "last_observed_at": case.last_observed_at,
        "observation_count": count,
        "revision": case.revision,
    }


@begin_session
def list_review_cases(*, perms: ResolvedPermissions, filters: dict, limit: int, offset: int, session: Session = None):  # type: ignore
    clauses, event_filters = _conditions(perms, filters)
    case = IntelligenceReviewCase
    base = _base(clauses)
    total = (
        session.scalar(
            select(func.count(case.id)).join(Rom, Rom.id == case.rom_id).where(*clauses)
        )
        or 0
    )
    group_clauses, _ = _conditions(perms, {**filters, "group": None})
    group_rows = session.execute(
        select(case.problem_group, func.count(case.id))
        .join(Rom, Rom.id == case.rom_id)
        .where(*group_clauses)
        .group_by(case.problem_group)
        .order_by(case.problem_group)
    ).all()
    ordering = (
        (case.last_observed_at.desc(), case.id.desc())
        if filters.get("sort") == "date"
        else (case.priority.desc(), case.last_observed_at.desc(), case.id.desc())
    )
    rows = session.execute(
        base.options(defer(case.decision))
        .order_by(*ordering)
        .offset(offset)
        .limit(limit)
    ).all()
    ids = [row[0].id for row in rows]
    counts = {}
    if ids:
        obs = IntelligenceReviewObservation
        extra = event_filters[1:]
        counts = dict(
            session.execute(
                select(obs.case_id, func.count(obs.id))
                .where(obs.case_id.in_(ids), *extra)
                .group_by(obs.case_id)
            ).all()
        )
    generation = session.get(IntelligenceReviewGeneration, 1)
    authority = session.get(MetadataLearningModelState, "global")
    pending = bool(
        session.scalar(
            select(exists().where(IntelligenceReviewOutbox.processed.is_(False)))
        )
    )
    recovery_pending = bool(
        session.scalar(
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
    )
    return {
        "items": [
            _row(
                case_,
                name,
                file_name,
                platform_name,
                custom_name,
                counts.get(case_.id, 0),
            )
            for case_, name, file_name, platform_name, custom_name in rows
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
        "groups": [{"code": key, "count": count} for key, count in group_rows],
        "revision": generation.revision if generation and perms.is_admin else None,
        "authority_current": bool(
            generation
            and not pending
            and not recovery_pending
            and generation.unrecoverable_total == 0
            and generation.authority_complete
            and generation.authority_version
            == (authority.derived_state_version if authority else 0)
        ),
        "missing_diagnostics": (
            generation.unrecoverable_total if generation and perms.is_admin else None
        ),
    }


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
    case, name, file_name, platform_name, custom_name = row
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
        )
        .join(
            MetadataLearningEvent,
            MetadataLearningEvent.id == MetadataLearningLink.event_id,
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
    return {
        "case": _row(case, name, file_name, platform_name, custom_name, total),
        "decision": _sanitized_facts(case.decision, visible, perms),
        "links": [
            {"id": link.id, "provider": link.provider, "provider_id": link.provider_id}
            for link in links[:50]
        ],
        "links_truncated": len(links) > 50,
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
