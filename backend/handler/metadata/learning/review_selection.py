"""Create and validate durable review selection snapshots."""

from uuid import uuid4

from sqlalchemy import exists, func, select

from handler.database.base_handler import sync_session
from handler.metadata.learning.review_queries import _conditions
from handler.metadata.learning.review_selection_guard import (
    SelectionChanged,
    check_snapshot,
    permission_digest,
    snapshot,
)
from handler.metadata.learning.review_selection_worker import _actor, _filters
from models.intelligence_review import (
    IntelligenceReviewCase,
    IntelligenceReviewGeneration,
)
from models.intelligence_review_selection import (
    IntelligenceReviewSelection,
    IntelligenceReviewSelectionItem,
)
from models.rom import Rom


def _owned(session, selection_id, actor_id):
    selection = session.scalar(
        select(IntelligenceReviewSelection)
        .where(
            IntelligenceReviewSelection.id == selection_id,
            IntelligenceReviewSelection.actor_id == actor_id,
        )
        .with_for_update()
    )
    if selection is None:
        raise LookupError("selection_not_found")
    return selection


def _result(session, selection, perms, *, preview=False):
    item = IntelligenceReviewSelectionItem
    excluded = (
        session.scalar(
            select(func.count())
            .select_from(item)
            .where(item.selection_id == selection.id, item.excluded.is_(True))
        )
        or 0
    )
    examples = []
    if preview:
        examples = [
            dict(id=case_id, name=name or file_name)
            for case_id, name, file_name in session.execute(
                select(item.case_id, Rom.name, Rom.fs_name)
                .join(IntelligenceReviewCase, IntelligenceReviewCase.id == item.case_id)
                .join(Rom, Rom.id == IntelligenceReviewCase.rom_id)
                .where(item.selection_id == selection.id, item.excluded.is_(False))
                .order_by(item.case_id)
                .limit(10)
            ).all()
        ]
    generation = session.get(IntelligenceReviewGeneration, 1)
    return dict(
        id=selection.id,
        state=selection.state,
        selected_count=selection.selected_count - excluded,
        processed_count=selection.processed_count,
        conflict_count=selection.conflict_count,
        missing_diagnostics=(
            generation.unrecoverable_total if generation and perms.is_admin else None
        ),
        error_code=selection.error_code,
        preview=examples,
    )


def _validate_membership(session, selection, perms):
    item, case = IntelligenceReviewSelectionItem, IntelligenceReviewCase
    clauses, _ = _conditions(perms, _filters(selection))
    valid = (
        select(case.id).join(Rom, Rom.id == case.rom_id).where(*clauses).correlate(None)
    )
    current_count = (
        session.scalar(select(func.count()).select_from(valid.subquery())) or 0
    )
    stored_count = (
        session.scalar(
            select(func.count())
            .select_from(item)
            .where(item.selection_id == selection.id)
        )
        or 0
    )
    changed = session.scalar(
        select(
            exists(
                select(item.case_id)
                .outerjoin(case, case.id == item.case_id)
                .where(
                    item.selection_id == selection.id,
                    (case.id.is_(None))
                    | (case.revision != item.expected_revision)
                    | (~case.id.in_(valid)),
                )
            )
        )
    )
    if (
        (selection.mode == "filtered" and current_count != selection.selected_count)
        or stored_count != selection.selected_count
        or changed
    ):
        raise SelectionChanged("membership_changed")


def create_selection(actor_id, filters, mode):
    with sync_session.begin() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        selection = IntelligenceReviewSelection(
            id=str(uuid4()),
            actor_id=actor_id,
            filters=filters,
            mode=mode,
            permission_digest="",
            generation_revision=0,
            authority_version=0,
            outbox_watermark=0,
            cursor=0,
            state="building" if mode == "filtered" else "ready",
            selected_count=0,
            processed_count=0,
            conflict_count=0,
        )
        perms = _actor(session, selection)
        generation, authority, watermark = snapshot(session)
        selection.permission_digest = permission_digest(perms)
        selection.generation_revision = generation.revision
        selection.authority_version = authority
        selection.outbox_watermark = watermark
        session.add(selection)
        return _result(session, selection, perms)


def selection_action(actor_id, selection_id, action, case_ids=(), excluded=False):
    with sync_session.begin() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        selection = _owned(session, selection_id, actor_id)
        perms = _actor(session, selection)
        if permission_digest(perms) != selection.permission_digest:
            raise SelectionChanged("permission_changed")
        if action == "status":
            return _result(session, selection, perms)
        if action == "confirm" and selection.state in ("queued", "complete"):
            return _result(session, selection, perms)
        if action == "undo" and selection.state in ("undo_queued", "undone"):
            return _result(session, selection, perms)
        if action == "undo":
            if selection.state not in ("complete", "conflict"):
                raise SelectionChanged("selection_not_finished")
            generation, authority, watermark = snapshot(session)
            selection.generation_revision = generation.revision
            selection.authority_version = authority
            selection.outbox_watermark = watermark
            selection.state = "undo_queued"
            selection.error_code = None
            return _result(session, selection, perms)
        if selection.state != "ready":
            raise SelectionChanged("selection_not_ready")
        check_snapshot(session, selection, perms)
        _validate_membership(session, selection, perms)
        if action == "include":
            if selection.mode != "explicit":
                raise SelectionChanged("invalid_selection_mode")
            ids = set(case_ids)
            case = IntelligenceReviewCase
            clauses, _ = _conditions(perms, _filters(selection))
            rows = session.execute(
                select(case.id, case.revision)
                .join(Rom, Rom.id == case.rom_id)
                .where(*clauses, case.id.in_(ids))
            ).all()
            if len(rows) != len(ids):
                raise SelectionChanged("selection_item_missing")
            existing = {
                item.case_id: item
                for item in session.scalars(
                    select(IntelligenceReviewSelectionItem).where(
                        IntelligenceReviewSelectionItem.selection_id == selection.id,
                        IntelligenceReviewSelectionItem.case_id.in_(ids),
                    )
                ).all()
            }
            for case_id, revision in rows:
                if case_id not in existing:
                    session.add(
                        IntelligenceReviewSelectionItem(
                            selection_id=selection.id,
                            case_id=case_id,
                            expected_revision=revision,
                            excluded=False,
                            state="pending",
                        )
                    )
                    selection.selected_count += 1
                else:
                    existing[case_id].excluded = False
            selection.previewed = False
            session.flush()
        elif action == "exclude":
            ids = set(case_ids)
            items = session.scalars(
                select(IntelligenceReviewSelectionItem).where(
                    IntelligenceReviewSelectionItem.selection_id == selection.id,
                    IntelligenceReviewSelectionItem.case_id.in_(ids),
                )
            ).all()
            if len(items) != len(ids):
                raise SelectionChanged("selection_item_missing")
            for item in items:
                item.excluded = excluded
            selection.previewed = False
            session.flush()
        elif action == "preview":
            selection.previewed = True
        elif action == "confirm":
            if not selection.previewed:
                raise SelectionChanged("preview_required")
            if _result(session, selection, perms)["selected_count"] == 0:
                raise SelectionChanged("selection_empty")
            selection.state = "queued"
        check_snapshot(session, selection, _actor(session, selection))
        return _result(session, selection, perms, preview=action == "preview")


def selection_membership(actor_id, selection_id, case_ids):
    with sync_session.begin() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        selection = _owned(session, selection_id, actor_id)
        perms = _actor(session, selection)
        check_snapshot(session, selection, perms)
        items = session.scalars(
            select(IntelligenceReviewSelectionItem).where(
                IntelligenceReviewSelectionItem.selection_id == selection.id,
                IntelligenceReviewSelectionItem.case_id.in_(set(case_ids)),
            )
        ).all()
        selected = {item.case_id for item in items if not item.excluded}
        return [
            {"case_id": case_id, "selected": case_id in selected}
            for case_id in case_ids
        ]
