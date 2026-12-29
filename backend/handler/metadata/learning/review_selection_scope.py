"""Case-scoped selection membership, authority and pending-work checks."""

from datetime import date

from sqlalchemy import case as sql_case
from sqlalchemy import exists, func, or_, select

from handler.metadata.learning.review_queries import _conditions
from models.intelligence_review import (
    IntelligenceReviewCase,
    IntelligenceReviewOutbox,
    IntelligenceReviewRecovery,
)
from models.intelligence_review_selection import IntelligenceReviewSelectionItem
from models.metadata_learning import (
    MetadataLearningEvent,
    MetadataLearningEventKind,
    MetadataLearningModelState,
)
from models.rom import Rom
from models.scan_operation import ScanOperationItem
from models.storage import PlatformStorageMapping


def filters_for(selection):
    result = dict(selection.filters)
    for key in ("start", "end"):
        if result.get(key):
            result[key] = date.fromisoformat(result[key])
    return result


def check_scope(session, selection, perms, *, membership=False):
    # Imported here to keep the exception contract independent of the SQL helpers.
    from handler.metadata.learning.review_selection_guard import SelectionChanged

    item, case = IntelligenceReviewSelectionItem, IntelligenceReviewCase
    selected = (
        select(case.id, case.rom_id, case.mapping_id)
        .join(item, item.case_id == case.id)
        .where(item.selection_id == selection.id, item.excluded.is_(False))
    )
    selected_ids = selected.with_only_columns(case.id).subquery()
    selected_cases = selected.subquery()
    active = exists(
        select(MetadataLearningEvent.id).where(
            MetadataLearningEvent.rom_id == case.rom_id,
            MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
            MetadataLearningEvent.is_active.is_(True),
        )
    )
    retracted = exists(
        select(MetadataLearningEvent.id).where(
            MetadataLearningEvent.rom_id == case.rom_id,
            MetadataLearningEvent.kind == MetadataLearningEventKind.RETRACT,
        )
    )
    actual_status = sql_case(
        (active, "confirmed"),
        (retracted, "revoked"),
        (case.decision["level"].as_string() == "exact", "recognized"),
        else_="open",
    )
    authority_missing = session.scalar(
        select(
            exists().where(
                MetadataLearningEvent.id.is_not(None),
                ~exists(
                    select(MetadataLearningModelState.scope_key).where(
                        MetadataLearningModelState.scope_key == "global"
                    )
                ),
            )
        )
    )
    affected_authority = case.id.in_(select(selected_ids.c.id))
    selection_filters = filters_for(selection)
    if selection.mode == "filtered" and selection_filters.get("status"):
        status = selection_filters["status"]
        desired_status = "open" if status in ("conflict", "uncertain") else status
        other_filters, _ = _conditions(perms, {**selection_filters, "status": None})
        candidates = (
            select(case.id).join(Rom, Rom.id == case.rom_id).where(*other_filters)
        )
        affected_authority = or_(
            affected_authority,
            case.id.in_(candidates)
            & or_(case.status == desired_status, actual_status == desired_status),
        )
    if authority_missing or session.scalar(
        select(exists().where(affected_authority, case.status != actual_status))
    ):
        raise SelectionChanged("authority_changed")

    pending = IntelligenceReviewOutbox
    relevant = exists(
        select(selected_cases.c.id).where(
            selected_cases.c.rom_id == pending.rom_id,
            or_(
                selected_cases.c.mapping_id == pending.mapping_id,
                pending.facts["kind"].as_string() == "authority_changed",
            ),
        )
    )
    if selection.mode == "filtered":
        # An unprojected ROM can enter the filter. Bound that possibility by
        # stable identity predicates; mutable decision predicates need projection.
        f = filters_for(selection)
        possible = [Rom.id == pending.rom_id]
        if f.get("platform_id") is not None:
            possible.append(Rom.platform_id == f["platform_id"])
        term = f.get("search", "").strip()
        if term:
            escaped = (
                term.lower()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            possible.append(
                func.lower(func.coalesce(Rom.name, "")).like(
                    f"%{escaped}%", escape="\\"
                )
                | func.lower(Rom.fs_name).like(f"%{escaped}%", escape="\\")
            )
        relevant = or_(relevant, exists(select(Rom.id).where(*possible)))
    if session.scalar(select(exists().where(pending.processed.is_(False), relevant))):
        raise SelectionChanged("projection_not_current")
    scan = ScanOperationItem
    recovery = IntelligenceReviewRecovery
    affected_recovery = exists(
        select(selected_cases.c.id).where(
            selected_cases.c.mapping_id == scan.mapping_id,
            or_(
                scan.checkpoint["rom_id"].as_integer() == selected_cases.c.rom_id,
                scan.checkpoint["rom_id"].as_integer().is_(None),
            ),
        )
    )
    if selection.mode == "filtered":
        f = filters_for(selection)
        possible_mapping = [PlatformStorageMapping.id == scan.mapping_id]
        if f.get("platform_id") is not None:
            possible_mapping.append(
                PlatformStorageMapping.platform_id == f["platform_id"]
            )
        rom_id = scan.checkpoint["rom_id"].as_integer()
        possible_rom = [Rom.id == rom_id]
        term = f.get("search", "").strip()
        if term:
            escaped = (
                term.lower()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            possible_rom.append(
                func.lower(func.coalesce(Rom.name, "")).like(
                    f"%{escaped}%", escape="\\"
                )
                | func.lower(Rom.fs_name).like(f"%{escaped}%", escape="\\")
            )
        affected_recovery = or_(
            affected_recovery,
            exists(select(PlatformStorageMapping.id).where(*possible_mapping))
            & or_(rom_id.is_(None), exists(select(Rom.id).where(*possible_rom))),
        )
    if session.scalar(
        select(
            exists(
                select(scan.id)
                .outerjoin(recovery, recovery.scan_item_id == scan.id)
                .where(
                    scan.review_enqueue_failed.is_(True),
                    scan.review_failure_version
                    > func.coalesce(recovery.failure_version, 0),
                    affected_recovery,
                )
            )
        )
    ):
        raise SelectionChanged("projection_not_current")
    if not membership:
        return
    stored_count = (
        session.scalar(
            select(func.count())
            .select_from(item)
            .where(item.selection_id == selection.id)
        )
        or 0
    )
    if stored_count != selection.selected_count:
        raise SelectionChanged("membership_changed")
    clauses, _ = _conditions(perms, filters_for(selection))
    valid = (
        select(case.id).join(Rom, Rom.id == case.rom_id).where(*clauses).correlate(None)
    )
    expected = sql_case(
        (item.state == "reserved", item.resulting_revision),
        else_=item.expected_revision,
    )
    changed = session.scalar(
        select(
            exists(
                select(item.case_id)
                .outerjoin(case, case.id == item.case_id)
                .where(
                    item.selection_id == selection.id,
                    item.excluded.is_(False),
                    or_(
                        case.id.is_(None),
                        case.revision != expected,
                        ~case.id.in_(valid),
                    ),
                )
            )
        )
    )
    missing = selection.mode == "filtered" and session.scalar(
        select(
            exists(
                valid.where(
                    ~exists(
                        select(item.case_id).where(
                            item.selection_id == selection.id,
                            item.case_id == case.id,
                        )
                    )
                )
            )
        )
    )
    if changed or missing:
        raise SelectionChanged("membership_changed")
