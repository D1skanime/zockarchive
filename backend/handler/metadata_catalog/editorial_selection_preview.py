"""Prepare a consistent, bounded-memory editorial selection preview."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_authority,
)
from handler.metadata_catalog.editorial_selection_membership import _matching_rows
from handler.metadata_catalog.editorial_selection_pages import BATCH_SIZE, filtered_page
from models.metadata_catalog import (
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
)
from models.metadata_catalog_identity_conflicts import CatalogIdentityConflictGroup
from models.metadata_catalog_selection import (
    CatalogEditorialConflictSelectionItem,
    CatalogEditorialSelection,
    CatalogEditorialSelectionItem,
)


def _progress(
    selection_id: str, revision: int, action: str, attempt: int, processed: int
) -> None:
    with sync_session.begin() as session:
        selection = session.scalar(
            select(CatalogEditorialSelection)
            .where(CatalogEditorialSelection.id == selection_id)
            .with_for_update()
        )
        if (
            selection is None
            or selection.state != "previewing"
            or selection.revision != revision
            or selection.preview_action != action
            or selection.preview_attempt != attempt
        ):
            raise EditorialSelectionChanged("selection_changed")
        check_authority(session, selection)
        selection.processed_count = processed


def _samples(session, selection, ids: list[int | str]) -> list[str]:
    if not ids:
        return []
    if selection.target == "conflict":
        return [str(value) for value in ids]
    if selection.target == "catalog":
        return list(
            session.scalars(
                select(CatalogEntry.catalog_id)
                .where(
                    CatalogEntry.generation_id == selection.generation_id,
                    CatalogEntry.id.in_(ids),
                )
                .order_by(CatalogEntry.id)
            ).all()
        )
    return [
        f"{catalog_id}: {field} {locale}"
        for catalog_id, field, locale in session.execute(
            select(
                CatalogCurationDraft.catalog_id,
                CatalogCurationField.field,
                CatalogCurationField.locale,
            )
            .join(
                CatalogCurationDraft,
                CatalogCurationDraft.id == CatalogCurationField.draft_id,
            )
            .where(CatalogCurationField.id.in_(ids))
            .order_by(CatalogCurationField.id)
        ).all()
    ]


def _explicit_page(session, selection, after: int | str):
    item_model = (
        CatalogEditorialConflictSelectionItem
        if selection.target == "conflict"
        else CatalogEditorialSelectionItem
    )
    key_column = (
        item_model.source_key
        if selection.target == "conflict"
        else item_model.source_id
    )
    key_name = "source_key" if selection.target == "conflict" else "source_id"
    items = list(
        session.scalars(
            select(item_model)
            .where(
                item_model.selection_id == selection.id,
                key_column > after,
            )
            .order_by(key_column)
            .limit(BATCH_SIZE)
        ).all()
    )
    ids = [getattr(item, key_name) for item in items]
    if selection.target == "catalog":
        names = (
            dict(
                session.execute(
                    select(CatalogEntry.id, CatalogEntry.catalog_id).where(
                        CatalogEntry.generation_id == selection.generation_id,
                        CatalogEntry.id.in_(ids),
                    )
                ).all()
            )
            if ids
            else {}
        )
        if len(names) != len(ids):
            raise EditorialSelectionChanged("selection_membership_changed")
        values = list(names.values())
    else:
        values = ids
    rows = _matching_rows(session, selection, values) if values else []
    revisions = dict(rows)
    if len(revisions) != len(items) or any(
        revisions.get(getattr(item, key_name)) != item.expected_revision
        for item in items
    ):
        raise EditorialSelectionChanged("selection_membership_changed")
    return items


def _filtered_page(session, selection, cursor):
    rows, next_cursor = filtered_page(session, selection, cursor)
    ids = [source_id for source_id, _ in rows]
    item_model = (
        CatalogEditorialConflictSelectionItem
        if selection.target == "conflict"
        else CatalogEditorialSelectionItem
    )
    key_column = (
        item_model.source_key
        if selection.target == "conflict"
        else item_model.source_id
    )
    key_name = "source_key" if selection.target == "conflict" else "source_id"
    items = (
        {
            getattr(item, key_name): item
            for item in session.scalars(
                select(item_model).where(
                    item_model.selection_id == selection.id,
                    key_column.in_(ids),
                )
            ).all()
        }
        if ids
        else {}
    )
    if len(items) != len(rows) or any(
        source_id not in items or items[source_id].expected_revision != revision
        for source_id, revision in rows
    ):
        raise EditorialSelectionChanged("selection_membership_changed")
    return [items[source_id] for source_id, _ in rows], next_cursor


def _calculate(
    selection_id: str,
    revision: int,
    action: str,
    attempt: int,
    *,
    expected_state: str = "previewing",
    on_progress=None,
) -> dict:
    processed = excluded = 0
    conflicts = individual_review = 0
    examples: list[str] = []
    package_facts = {
        "added": 0,
        "changed": 0,
        "unchanged": 0,
        "excluded": 0,
        "unknown": 0,
    }
    with sync_session() as session:
        isolation = (
            "SERIALIZABLE"
            if session.get_bind().dialect.name == "sqlite"
            else "REPEATABLE READ"
        )
        session.connection(execution_options={"isolation_level": isolation})
        selection = session.get(CatalogEditorialSelection, selection_id)
        if (
            selection is None
            or selection.state != expected_state
            or selection.revision != revision
            or selection.preview_action != action
            or selection.preview_attempt != attempt
        ):
            raise EditorialSelectionChanged("selection_changed")
        check_authority(session, selection)
        target = selection.target
        cursor = None
        after = "" if selection.target == "conflict" else 0
        while True:
            if selection.mode == "filtered":
                items, cursor = _filtered_page(session, selection, cursor)
            else:
                items = _explicit_page(session, selection, after)
                after = (
                    (
                        items[-1].source_key
                        if selection.target == "conflict"
                        else items[-1].source_id
                    )
                    if items
                    else after
                )
            processed += len(items)
            excluded += sum(item.excluded for item in items)
            if action == "package_preview":
                from handler.metadata_catalog.package_preview_facts import (
                    package_preview_facts,
                )

                for key, count in package_preview_facts(
                    session, selection.generation_id, items, selection.id
                ).items():
                    package_facts[key] += count
            if selection.target == "conflict":
                keys = [item.source_key for item in items if not item.excluded]
                conflicts += sum(
                    key.startswith(("evidence:", "contribution:")) for key in keys
                )
                identity_ids = [
                    key.removeprefix("identity:")
                    for key in keys
                    if key.startswith("identity:")
                ]
                if identity_ids:
                    statuses = session.execute(
                        select(
                            CatalogIdentityConflictGroup.id,
                            CatalogIdentityConflictGroup.review_status,
                        ).where(
                            CatalogIdentityConflictGroup.generation_id
                            == selection.generation_id,
                            CatalogIdentityConflictGroup.id.in_(identity_ids),
                        )
                    ).all()
                    if len(statuses) != len(identity_ids):
                        raise EditorialSelectionChanged("selection_membership_changed")
                    conflicts += sum(status == "confirmed" for _, status in statuses)
                    individual_review += sum(
                        status != "not_conflict" for _, status in statuses
                    )
            if action != "package_preview" and len(examples) < 10:
                examples.extend(
                    _samples(
                        session,
                        selection,
                        [
                            (
                                item.source_key
                                if selection.target == "conflict"
                                else item.source_id
                            )
                            for item in items
                            if not item.excluded
                        ][: 10 - len(examples)],
                    )
                )
            if (
                processed
                and processed % (BATCH_SIZE * 10) == 0
                and session.get_bind().dialect.name != "sqlite"
            ):
                if on_progress is None:
                    _progress(selection_id, revision, action, attempt, processed)
                else:
                    on_progress(processed)
            if selection.mode == "filtered" and cursor is None:
                break
            if selection.mode == "explicit" and len(items) < BATCH_SIZE:
                break
        if (
            processed != selection.selected_count
            or excluded != selection.excluded_count
        ):
            raise EditorialSelectionChanged("selection_membership_changed")
    return {
        "eligible": (
            (package_facts["added"] + package_facts["changed"])
            if action == "package_preview"
            else processed - excluded
        ),
        "excluded": excluded,
        "field_changes": (
            (package_facts["added"] + package_facts["changed"])
            if action == "package_preview"
            else 0
        ),
        "conflict_count": conflicts if target == "conflict" else None,
        "individual_review_count": individual_review if target == "conflict" else None,
        "samples": examples,
        "package_facts": package_facts if action == "package_preview" else None,
    }


def build_editorial_preview(
    selection_id: str, revision: int, action: str, attempt: int
) -> None:
    try:
        counts = _calculate(selection_id, revision, action, attempt)
        with sync_session.begin() as session:
            selection = session.scalar(
                select(CatalogEditorialSelection)
                .where(CatalogEditorialSelection.id == selection_id)
                .with_for_update()
            )
            if (
                selection is None
                or selection.state != "previewing"
                or selection.revision != revision
                or selection.preview_action != action
                or selection.preview_attempt != attempt
            ):
                raise EditorialSelectionChanged("selection_changed")
            check_authority(
                session, selection, lock_generation=action == "package_preview"
            )
            if action == "package_preview":
                from handler.metadata_catalog.editorial_namespace_revision import (
                    lock_global_projection_revision,
                    lock_namespace_revision,
                )

                if (
                    lock_global_projection_revision(session)
                    != selection.package_global_revision
                ):
                    raise EditorialSelectionChanged("selection_sources_changed")
                if (
                    lock_namespace_revision(session, selection.namespace)
                    != selection.package_namespace_revision
                ):
                    raise EditorialSelectionChanged("selection_sources_changed")
            selection.preview_counts = counts
            selection.processed_count = selection.selected_count
            selection.state = "ready"
    except Exception as error:
        with sync_session.begin() as session:
            selection = session.scalar(
                select(CatalogEditorialSelection)
                .where(CatalogEditorialSelection.id == selection_id)
                .with_for_update()
            )
            if (
                selection is not None
                and selection.state == "previewing"
                and selection.revision == revision
                and selection.preview_attempt == attempt
            ):
                selection.failed_stage = "previewing"
                selection.state = (
                    "stale"
                    if isinstance(error, (EditorialSelectionChanged, ValueError))
                    else "failed"
                )
                selection.error_code = (
                    "selection_changed"
                    if selection.state == "stale"
                    else "selection_preview_failed"
                )
        raise
