"""Read bounded selection pages through the editorial list predicates."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.database.metadata_catalog_conflict_overview import (
    MetadataCatalogConflictOverview,
)
from handler.database.metadata_catalog_editorial import contribution_query
from handler.database.metadata_catalog_search import MetadataCatalogSearch
from models.metadata_catalog import CatalogCurationField, CatalogEntry
from models.metadata_catalog_provider_projection import CatalogContributionProviderBuild
from models.metadata_catalog_selection import CatalogEditorialSelection

BATCH_SIZE = 100


def conflict_page(
    session: Session,
    selection: CatalogEditorialSelection,
    cursor: str | None,
    source_ids: dict | None = None,
) -> dict:
    filters = selection.filters
    result = MetadataCatalogConflictOverview.list_conflict_overview.__wrapped__(
        MetadataCatalogConflictOverview(),
        selection.namespace,
        filters.get("kind"),
        filters.get("provider"),
        filters.get("platform"),
        filters.get("platform_missing", False),
        filters.get("status"),
        datetime.fromisoformat(filters["since"]) if filters.get("since") else None,
        datetime.fromisoformat(filters["until"]) if filters.get("until") else None,
        filters.get("sort") or "newest",
        cursor,
        BATCH_SIZE,
        risk=filters.get("risk"),
        source_ids=source_ids,
        session=session,
    )
    if result["generation_id"] != selection.generation_id or result["state"] != "ready":
        raise ValueError("selection_conflict_index_not_ready")
    return result


def filtered_page(
    session: Session, selection: CatalogEditorialSelection, cursor: str | None
) -> tuple[list[tuple[int | str, int]], str | None]:
    filters = selection.filters
    if selection.target == "conflict":
        result = conflict_page(session, selection, cursor)
        return [
            (f"{item['source']}:{item['id']}", item["revision"])
            for item in result["items"]
        ], result["next_cursor"]
    if selection.target == "contribution":
        if filters.get("provider"):
            build = session.get(CatalogContributionProviderBuild, selection.namespace)
            if build is None or build.state != "ready":
                raise ValueError("contribution_provider_index_not_ready")
        statement = contribution_query(
            namespace=selection.namespace,
            field=filters.get("field"),
            locale=filters.get("locale"),
            platform=filters.get("platform"),
            provider=filters.get("provider"),
            status=filters.get("status"),
            query=filters.get("query"),
        ).with_only_columns(
            CatalogCurationField.id,
            CatalogCurationField.revision,
            maintain_column_froms=True,
        )
        after = int(cursor) if cursor else 0
        rows = session.execute(
            statement.where(CatalogCurationField.id > after)
            .order_by(CatalogCurationField.id)
            .limit(BATCH_SIZE + 1)
        ).all()
        more = len(rows) > BATCH_SIZE
        rows = rows[:BATCH_SIZE]
        return [(row[0], row[1]) for row in rows], str(rows[-1][0]) if more else None
    result = MetadataCatalogSearch.search_catalog_entries.__wrapped__(
        MetadataCatalogSearch(),
        namespace=selection.namespace,
        query=filters.get("query"),
        platform=filters.get("platform"),
        platform_missing=filters.get("platform_missing", False),
        provider=filters.get("provider"),
        contribution_status=filters.get("status"),
        locale=filters.get("locale"),
        missing=filters.get("missing"),
        sort="id_asc",
        cursor=cursor,
        limit=BATCH_SIZE,
        session=session,
    )
    if (
        result["generation_id"] != selection.generation_id
        or result["projection_version"] != selection.projection_version
    ):
        raise ValueError("selection_generation_changed")
    identities = [item["catalog_id"] for item in result["items"]]
    id_map = (
        dict(
            session.execute(
                select(CatalogEntry.catalog_id, CatalogEntry.id).where(
                    CatalogEntry.generation_id == selection.generation_id,
                    CatalogEntry.catalog_id.in_(identities),
                )
            ).all()
        )
        if identities
        else {}
    )
    if len(id_map) != len(identities):
        raise ValueError("selection_membership_changed")
    return [
        (id_map[item["catalog_id"]], item["revision"]) for item in result["items"]
    ], result["next_cursor"]
