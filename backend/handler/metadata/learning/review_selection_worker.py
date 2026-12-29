"""Bounded review-selection projection and reservation worker."""

from sqlalchemy import select

from handler.auth.permissions import resolve_permissions
from handler.database.base_handler import sync_session
from handler.metadata.learning.review_queries import _conditions
from handler.metadata.learning.review_selection_guard import (
    SelectionChanged,
    check_snapshot,
)
from handler.metadata.learning.review_selection_scope import check_scope, filters_for
from models.intelligence_review import IntelligenceReviewCase
from models.intelligence_review_selection import (
    IntelligenceReviewSelection,
    IntelligenceReviewSelectionItem,
)
from models.permission import PermAction, PermEntity
from models.rom import Rom
from models.user import User

CHUNK_SIZE = 100


def _actor(session, selection):
    actor = session.get(User, selection.actor_id)
    if actor is None or not actor.enabled:
        raise SelectionChanged("actor_unavailable")
    perms = resolve_permissions(actor, session=session)
    if not all(
        perms.allows(PermEntity.ROMS, action, owned=False)
        for action in (PermAction.READ, PermAction.WRITE)
    ):
        raise SelectionChanged("permission_changed")
    return perms


def _build(session, selection, perms):
    case = IntelligenceReviewCase
    clauses, _ = _conditions(perms, filters_for(selection))
    rows = session.execute(
        select(case.id, case.revision)
        .join(Rom, Rom.id == case.rom_id)
        .where(*clauses, case.id > selection.cursor)
        .order_by(case.id)
        .limit(CHUNK_SIZE)
    ).all()
    for case_id, revision in rows:
        session.add(
            IntelligenceReviewSelectionItem(
                selection_id=selection.id,
                case_id=case_id,
                expected_revision=revision,
                excluded=False,
                state="pending",
            )
        )
    if rows:
        selection.cursor = rows[-1].id
        selection.selected_count += len(rows)
    check_snapshot(session, selection, _actor(session, selection))
    if len(rows) < CHUNK_SIZE:
        session.flush()
        check_scope(session, selection, perms, membership=True)
        selection.state = "ready"


def _apply(session, selection, perms):
    generation = check_snapshot(session, selection, perms)
    check_scope(session, selection, perms, membership=True)
    items = session.scalars(
        select(IntelligenceReviewSelectionItem)
        .where(
            IntelligenceReviewSelectionItem.selection_id == selection.id,
            IntelligenceReviewSelectionItem.state == "pending",
            IntelligenceReviewSelectionItem.excluded.is_(False),
        )
        .order_by(IntelligenceReviewSelectionItem.case_id)
        .limit(CHUNK_SIZE)
    ).all()
    ids = [item.case_id for item in items]
    cases = (
        {
            item.id: item
            for item in session.scalars(
                select(IntelligenceReviewCase)
                .where(IntelligenceReviewCase.id.in_(ids))
                .order_by(IntelligenceReviewCase.id)
                .with_for_update()
            ).all()
        }
        if ids
        else {}
    )
    for item in items:
        case = cases.get(item.case_id)
        if (
            case is None
            or case.revision != item.expected_revision
            or case.reserved_by_selection
        ):
            item.state = "conflict"
            selection.conflict_count += 1
            continue
        case.reserved_by_selection = selection.id
        case.revision += 1
        generation.revision += 1
        item.resulting_revision = case.revision
        item.state = "reserved"
        selection.processed_count += 1
    selection.generation_revision = generation.revision
    check_snapshot(session, selection, _actor(session, selection))
    if len(items) < CHUNK_SIZE:
        selection.state = "complete"


def _undo(session, selection, perms):
    generation = check_snapshot(session, selection, perms)
    items = session.scalars(
        select(IntelligenceReviewSelectionItem)
        .where(
            IntelligenceReviewSelectionItem.selection_id == selection.id,
            IntelligenceReviewSelectionItem.state == "reserved",
        )
        .order_by(IntelligenceReviewSelectionItem.case_id)
        .limit(CHUNK_SIZE)
    ).all()
    ids = [item.case_id for item in items]
    cases = (
        {
            case.id: case
            for case in session.scalars(
                select(IntelligenceReviewCase)
                .where(IntelligenceReviewCase.id.in_(ids))
                .order_by(IntelligenceReviewCase.id)
                .with_for_update()
            ).all()
        }
        if ids
        else {}
    )
    for item in items:
        case = cases.get(item.case_id)
        if (
            case is None
            or case.revision != item.resulting_revision
            or case.reserved_by_selection != selection.id
        ):
            item.state = "undo_conflict"
            selection.conflict_count += 1
            continue
        case.reserved_by_selection = None
        case.revision += 1
        generation.revision += 1
        item.state = "undone"
    selection.generation_revision = generation.revision
    check_snapshot(session, selection, _actor(session, selection))
    if len(items) < CHUNK_SIZE:
        selection.state = "undone"


def process_review_selection() -> None:
    """Process one short transaction; failures preserve prior completed chunks."""
    selection_id = None
    try:
        with sync_session.begin() as session:
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
            selection = session.scalar(
                select(IntelligenceReviewSelection)
                .where(
                    IntelligenceReviewSelection.state.in_(
                        ("building", "queued", "undo_queued")
                    )
                )
                .order_by(
                    IntelligenceReviewSelection.created_at,
                    IntelligenceReviewSelection.id,
                )
                .limit(1)
                .with_for_update(skip_locked=True)
            )
            if selection is None:
                return
            selection_id = selection.id
            perms = _actor(session, selection)
            check_snapshot(session, selection, perms)
            if selection.state == "building":
                _build(session, selection, perms)
            elif selection.state == "queued":
                _apply(session, selection, perms)
            else:
                _undo(session, selection, perms)
    except SelectionChanged as exc:
        if selection_id is None:
            return
        with sync_session.begin() as session:
            selection = session.get(
                IntelligenceReviewSelection, selection_id, with_for_update=True
            )
            if selection and selection.state in ("building", "queued", "undo_queued"):
                selection.state = "conflict"
                selection.error_code = str(exc)
