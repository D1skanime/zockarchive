"""Bounded, owner-scoped history of package preparations."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.publication_service import publication_response
from handler.metadata_catalog.publisher_authority import check_publisher_authority
from models.metadata_catalog_publication import CatalogPublication
from models.metadata_catalog_selection import CatalogEditorialSelection


def list_publications(
    actor_id: int,
    credential_id: int | None,
    namespace: str,
    cursor: str | None,
    limit: int,
) -> dict:
    import base64
    import json
    from datetime import datetime

    from sqlalchemy import and_, or_

    after_date = after_id = None
    if cursor:
        try:
            data = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")))
            if (
                not isinstance(data, list)
                or len(data) != 3
                or data[0] != namespace
                or not isinstance(data[2], str)
                or len(data[2]) != 36
            ):
                raise ValueError("invalid_cursor")
            after_date = datetime.fromisoformat(data[1])
            after_id = data[2]
        except (ValueError, TypeError, UnicodeError) as error:
            raise ValueError("invalid_publication_cursor") from error
    with sync_session() as session:
        query = (
            select(CatalogPublication, CatalogEditorialSelection)
            .join(
                CatalogEditorialSelection,
                CatalogEditorialSelection.id == CatalogPublication.selection_id,
            )
            .where(
                CatalogPublication.actor_id == actor_id,
                CatalogPublication.namespace == namespace,
                CatalogPublication.credential_id == credential_id,
            )
        )
        if after_date is not None:
            query = query.where(
                or_(
                    CatalogPublication.created_at < after_date,
                    and_(
                        CatalogPublication.created_at == after_date,
                        CatalogPublication.id < after_id,
                    ),
                )
            )
        rows = session.execute(
            query.order_by(
                CatalogPublication.created_at.desc(), CatalogPublication.id.desc()
            ).limit(limit + 1)
        ).all()
        more = len(rows) > limit
        rows = rows[:limit]
        for _, selection in rows:
            check_publisher_authority(session, selection, check_generation=False)
        next_cursor = (
            base64.urlsafe_b64encode(
                json.dumps(
                    [namespace, rows[-1][0].created_at.isoformat(), rows[-1][0].id]
                ).encode()
            ).decode()
            if more
            else None
        )
        from handler.metadata_catalog.publication_visibility import (
            publication_status_overrides,
        )

        overrides = publication_status_overrides(
            session, namespace, [job for job, _ in rows]
        )
        items = []
        for job, _ in rows:
            item = publication_response(job)
            if job.id in overrides:
                item.update(state="stale", error_code=overrides[job.id])
            items.append(item)
        return {"items": items, "next_cursor": next_cursor}
