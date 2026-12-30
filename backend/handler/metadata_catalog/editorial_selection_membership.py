"""Revision-checked, page-bounded edits to an editorial selection."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.database.metadata_catalog_editorial import contribution_query
from handler.metadata_catalog.catalog_filter import (
    catalog_conditions,
    catalog_query_condition,
)
from handler.metadata_catalog.editorial_conflict_membership import (
    matching_conflict_rows,
    parse_conflict_keys,
)
from handler.metadata_catalog.editorial_selection import (
    owned_selection,
    selection_response,
)
from handler.metadata_catalog.editorial_selection_guard import EditorialSelectionChanged
from handler.metadata_catalog.editorial_selection_limits import MAX_SELECTION_MEMBERS
from models.metadata_catalog import CatalogCurationField, CatalogEntry
from models.metadata_catalog_provider_projection import CatalogContributionProviderBuild
from models.metadata_catalog_selection import (
    CatalogEditorialConflictSelectionItem,
    CatalogEditorialSelectionItem,
)


def _ids(selection, source_ids):
    if (
        not source_ids
        or len(source_ids) > 100
        or len(set(source_ids)) != len(source_ids)
    ):
        raise ValueError("invalid_selection_items")
    if selection.target == "conflict":
        parse_conflict_keys(source_ids)
    elif selection.target == "contribution":
        if any(type(value) is not int or value < 1 for value in source_ids):
            raise ValueError("invalid_selection_items")
    elif any(
        not isinstance(value, str) or not value or len(value) > 64
        for value in source_ids
    ):
        raise ValueError("invalid_selection_items")


def _matching_rows(session, selection, source_ids):
    filters = selection.filters
    if selection.target == "conflict":
        return matching_conflict_rows(session, selection, source_ids)
    if selection.target == "contribution":
        if filters.get("provider"):
            build = session.get(CatalogContributionProviderBuild, selection.namespace)
            if build is None or build.state != "ready":
                raise EditorialSelectionChanged("contribution_provider_index_not_ready")
        stmt = contribution_query(
            namespace=selection.namespace,
            field=filters.get("field"),
            locale=filters.get("locale"),
            platform=filters.get("platform"),
            provider=filters.get("provider"),
            status=filters.get("status"),
            query=filters.get("query"),
        )
        return session.execute(
            stmt.with_only_columns(
                CatalogCurationField.id,
                CatalogCurationField.revision,
                maintain_column_froms=True,
            ).where(CatalogCurationField.id.in_(source_ids))
        ).all()
    conditions = catalog_conditions(
        selection.namespace,
        selection.generation_id,
        filters.get("platform"),
        filters.get("platform_missing", False),
        filters.get("provider"),
        filters.get("status"),
        filters.get("locale"),
        filters.get("missing"),
    )
    if filters.get("query"):
        conditions.append(
            catalog_query_condition(
                session,
                selection.generation_id,
                filters["query"],
                filters.get("provider"),
            )
        )
    return session.execute(
        select(CatalogEntry.id, CatalogEntry.revision).where(
            *conditions, CatalogEntry.catalog_id.in_(source_ids)
        )
    ).all()


def change_selection_membership(
    actor_id: int,
    credential_id: int | None,
    selection_id: str,
    expected_revision: int,
    source_ids: list[int | str],
    excluded: bool,
) -> dict:
    with sync_session.begin() as session:
        selection = owned_selection(session, selection_id, actor_id, credential_id)
        if selection.state != "ready" or selection.revision != expected_revision:
            raise EditorialSelectionChanged("selection_changed")
        _ids(selection, source_ids)
        rows = _matching_rows(session, selection, source_ids)
        if len(rows) != len(source_ids):
            raise EditorialSelectionChanged("selection_membership_changed")
        revisions = {row[0]: row[1] for row in rows}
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
        items = {
            getattr(item, key_name): item
            for item in session.scalars(
                select(item_model)
                .where(
                    item_model.selection_id == selection.id,
                    key_column.in_(revisions),
                )
                .with_for_update()
            ).all()
        }
        additions = sum(source_id not in items for source_id in revisions)
        if selection.selected_count + additions > MAX_SELECTION_MEMBERS:
            raise EditorialSelectionChanged("selection_limit_exceeded")
        changed = False
        for source_id, revision in revisions.items():
            item = items.get(source_id)
            if item is None:
                if selection.mode != "explicit" or excluded:
                    raise EditorialSelectionChanged("selection_item_missing")
                session.add(
                    item_model(
                        selection_id=selection.id,
                        **{key_name: source_id},
                        expected_revision=revision,
                        excluded=False,
                        state="pending",
                    )
                )
                selection.selected_count += 1
                changed = True
            elif item.expected_revision != revision:
                raise EditorialSelectionChanged("selection_membership_changed")
            elif item.excluded != excluded:
                item.excluded = excluded
                selection.excluded_count += 1 if excluded else -1
                changed = True
        if changed:
            selection.revision += 1
            selection.preview_revision = None
            selection.preview_action = None
            selection.preview_counts = None
        session.flush()
        return selection_response(selection)


def selection_membership(
    actor_id: int,
    credential_id: int | None,
    selection_id: str,
    source_ids: list[int | str],
) -> list[dict]:
    with sync_session.begin() as session:
        selection = owned_selection(
            session, selection_id, actor_id, credential_id, lock=False
        )
        _ids(selection, source_ids)
        if selection.target == "catalog":
            mapping = dict(
                session.execute(
                    select(CatalogEntry.catalog_id, CatalogEntry.id).where(
                        CatalogEntry.generation_id == selection.generation_id,
                        CatalogEntry.catalog_id.in_(source_ids),
                    )
                ).all()
            )
        else:
            mapping = {source_id: source_id for source_id in source_ids}
        internal_ids = list(mapping.values())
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
        selected = (
            set(
                session.scalars(
                    select(key_column).where(
                        item_model.selection_id == selection.id,
                        key_column.in_(internal_ids),
                        item_model.excluded.is_(False),
                    )
                ).all()
            )
            if internal_ids
            else set()
        )
        return [
            {"source_id": source_id, "selected": mapping.get(source_id) in selected}
            for source_id in source_ids
        ]
