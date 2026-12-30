"""Resumable, bounded materialization of community editorial selections."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_authority,
)
from handler.metadata_catalog.editorial_selection_limits import MAX_SELECTION_MEMBERS
from handler.metadata_catalog.editorial_selection_pages import filtered_page
from models.metadata_catalog_selection import (
    CatalogEditorialConflictSelectionItem,
    CatalogEditorialSelection,
    CatalogEditorialSelectionItem,
)


def process_selection_batch(selection_id: str) -> bool:
    with sync_session.begin() as session:
        selection = session.scalar(
            select(CatalogEditorialSelection)
            .where(CatalogEditorialSelection.id == selection_id)
            .with_for_update()
        )
        if selection is None or selection.state not in {"building", "validating"}:
            return False
        check_authority(session, selection)
        rows, next_cursor = filtered_page(session, selection, selection.cursor)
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
        if selection.state == "building":
            if selection.selected_count + len(rows) > MAX_SELECTION_MEMBERS:
                selection.state = "failed"
                selection.failed_stage = None
                selection.error_code = "selection_limit_exceeded"
                return False
            session.add_all(
                [
                    item_model(
                        selection_id=selection.id,
                        **{key_name: source_id},
                        expected_revision=revision,
                        excluded=False,
                        state="pending",
                    )
                    for source_id, revision in rows
                ]
            )
            selection.selected_count += len(rows)
        else:
            ids = [source_id for source_id, _ in rows]
            stored = (
                {
                    getattr(item, key_name): item.expected_revision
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
            if len(stored) != len(rows) or any(
                stored.get(source_id) != revision for source_id, revision in rows
            ):
                raise EditorialSelectionChanged("selection_membership_changed")
            selection.processed_count += len(rows)
        if next_cursor is not None:
            selection.cursor = next_cursor
        elif selection.state == "building":
            selection.state = "validating"
            selection.cursor = None
            selection.processed_count = 0
        else:
            if selection.processed_count != selection.selected_count:
                raise EditorialSelectionChanged("selection_membership_changed")
            selection.state = "ready"
            selection.cursor = None
            selection.processed_count = 0
        return selection.state in {"building", "validating"}


def build_editorial_selection(selection_id: str) -> None:
    try:
        while process_selection_batch(selection_id):
            pass
    except Exception as error:
        with sync_session.begin() as session:
            selection = session.scalar(
                select(CatalogEditorialSelection)
                .where(CatalogEditorialSelection.id == selection_id)
                .with_for_update()
            )
            if selection is not None and selection.state in {"building", "validating"}:
                selection.failed_stage = selection.state
                selection.state = (
                    "stale"
                    if isinstance(error, (EditorialSelectionChanged, ValueError))
                    else "failed"
                )
                selection.error_code = (
                    "selection_changed"
                    if selection.state == "stale"
                    else "selection_build_failed"
                )
        raise
