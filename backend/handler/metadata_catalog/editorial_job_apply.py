"""Apply one bounded batch of review or translation task assignments."""

from uuid import uuid4

from sqlalchemy import select

from handler.metadata_catalog.editorial_conflict_membership import parse_conflict_keys
from handler.metadata_catalog.editorial_job_locks import (
    lock_catalog_drafts,
    lock_field_dependencies,
)
from handler.metadata_catalog.editorial_selection_guard import check_authority
from handler.metadata_catalog.editorial_selection_membership import _matching_rows
from handler.metadata_catalog.editorial_selection_pages import BATCH_SIZE
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
)
from models.metadata_catalog_editorial_job import (
    CatalogEditorialJobEvent,
    CatalogEditorialJobResult,
    CatalogEditorialTask,
)
from models.metadata_catalog_identity_conflicts import CatalogIdentityConflictGroup
from models.metadata_catalog_selection import (
    CatalogEditorialConflictSelectionItem,
    CatalogEditorialSelectionItem,
)


def _lock_sources(session, selection, items):
    ids = [
        item.source_key if selection.target == "conflict" else item.source_id
        for item in items
    ]
    if not ids:
        return {}
    if selection.target == "catalog":
        rows = session.execute(
            select(CatalogEntry.id, CatalogEntry.catalog_id)
            .where(
                CatalogEntry.generation_id == selection.generation_id,
                CatalogEntry.id.in_(ids),
            )
            .order_by(CatalogEntry.id)
            .with_for_update()
        ).all()
        if selection.filters.get("status"):
            lock_catalog_drafts(
                session, selection.namespace, [row.catalog_id for row in rows]
            )
        return dict(rows)
    if selection.target == "contribution":
        lock_field_dependencies(session, ids)
        return {value: value for value in ids}
    parsed = parse_conflict_keys(ids)
    lock_field_dependencies(session, parsed["contribution"])
    for model, column, values in (
        (CatalogCommunityEvidence, CatalogCommunityEvidence.id, parsed["evidence"]),
        (
            CatalogIdentityConflictGroup,
            CatalogIdentityConflictGroup.id,
            parsed["identity"],
        ),
    ):
        if values:
            session.execute(
                select(column)
                .select_from(model)
                .where(column.in_(values))
                .order_by(column)
                .with_for_update()
            ).all()
    return {value: value for value in ids}


def apply_job_batch(session, job, selection) -> bool:
    item_model = (
        CatalogEditorialConflictSelectionItem
        if selection.target == "conflict"
        else CatalogEditorialSelectionItem
    )
    column = (
        item_model.source_key
        if selection.target == "conflict"
        else item_model.source_id
    )
    after = job.cursor_key if selection.target == "conflict" else job.cursor_id
    items = list(
        session.scalars(
            select(item_model)
            .where(item_model.selection_id == selection.id, column > after)
            .order_by(column)
            .limit(BATCH_SIZE)
        ).all()
    )
    locked = _lock_sources(session, selection, items)
    check_authority(session, selection, lock_generation=True)
    values = list(locked.values())
    revisions = dict(_matching_rows(session, selection, values)) if values else {}
    labels = {}
    if selection.target == "contribution" and locked:
        labels = {
            field_id: f"{catalog_id} · {field} · {locale}"
            for field_id, catalog_id, field, locale in session.execute(
                select(
                    CatalogCurationField.id,
                    CatalogCurationDraft.catalog_id,
                    CatalogCurationField.field,
                    CatalogCurationField.locale,
                )
                .join(
                    CatalogCurationDraft,
                    CatalogCurationDraft.id == CatalogCurationField.draft_id,
                )
                .where(CatalogCurationField.id.in_(locked))
            ).all()
        }
    results = []
    for item in items:
        source_id = (
            item.source_key if selection.target == "conflict" else item.source_id
        )
        external = locked.get(source_id)
        source_key = str(external if external is not None else source_id)
        if item.excluded:
            outcome, reason = "excluded", None
            job.excluded_count += 1
            task = None
        elif external is None or revisions.get(source_id) != item.expected_revision:
            outcome, reason = "conflict", "source_changed"
            job.conflict_count += 1
            task = None
        else:
            outcome, reason = "applied", None
            task = CatalogEditorialTask(
                id=str(uuid4()),
                job_id=job.id,
                source_key=source_key,
                source_revision=item.expected_revision,
                namespace=selection.namespace,
                generation_id=selection.generation_id,
                target=selection.target,
                action=job.action,
                locale=(
                    selection.filters.get("locale")
                    if job.action == "translation_assignment"
                    else None
                ),
                actor_id=job.actor_id,
                state="active",
                revision=1,
            )
            session.add(task)
            job.applied_count += 1
        results.append(
            CatalogEditorialJobResult(
                job_id=job.id,
                source_key=source_key,
                source_label=labels.get(source_id, source_key),
                expected_revision=item.expected_revision,
                outcome=outcome,
                reason=reason,
                task_id=task.id if task else None,
                task_revision=task.revision if task else None,
            )
        )
        job.processed_count += 1
    session.flush()
    session.add_all(results)
    if items:
        if selection.target == "conflict":
            job.cursor_key = items[-1].source_key
        else:
            job.cursor_id = items[-1].source_id
    if len(items) < BATCH_SIZE:
        job.state = "complete"
        selection.state = "completed"
        session.add(
            CatalogEditorialJobEvent(
                job_id=job.id, actor_id=job.actor_id, action="completed"
            )
        )
        return False
    return True
