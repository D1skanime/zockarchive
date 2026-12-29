"""Bounded, visibility-filtered reads for the intelligence review queue."""

from datetime import datetime, time, timezone
from typing import Any

from sqlalchemy import case as sql_case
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
    MetadataLearningEventKind,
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


def _effective_status():
    case = IntelligenceReviewCase
    active = exists(
        select(MetadataLearningEvent.id).where(
            MetadataLearningEvent.rom_id == case.rom_id,
            MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
            MetadataLearningEvent.is_active.is_(True),
        )
    )
    revoked = exists(
        select(MetadataLearningEvent.id).where(
            MetadataLearningEvent.rom_id == case.rom_id,
            MetadataLearningEvent.kind == MetadataLearningEventKind.RETRACT,
        )
    )
    return sql_case(
        (active, "confirmed"),
        (revoked, "revoked"),
        (case.decision["level"].as_string() == "exact", "recognized"),
        else_="open",
    )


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
        clauses.extend(
            (_effective_status() == "open", case.problem_group == "conflict")
        )
    elif selected_status == "uncertain":
        clauses.extend(
            (_effective_status() == "open", case.problem_group != "conflict")
        )
    elif selected_status:
        clauses.append(_effective_status() == selected_status)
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
            _effective_status().label("effective_status"),
        )
        .join(Rom, Rom.id == IntelligenceReviewCase.rom_id)
        .join(Platform, Platform.id == IntelligenceReviewCase.platform_id)
        .where(*clauses)
    )


def _row(
    case, rom_name, file_name, platform_name, custom_name, status, count: int
) -> dict[str, Any]:
    return {
        "id": case.id,
        "rom_id": case.rom_id,
        "platform_id": case.platform_id,
        "platform_name": custom_name or platform_name,
        "name": rom_name or file_name,
        "file_name": file_name,
        "status": status,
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
                effective_status,
                counts.get(case_.id, 0),
            )
            for case_, name, file_name, platform_name, custom_name, effective_status in rows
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
