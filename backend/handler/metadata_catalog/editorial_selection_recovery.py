"""Recover bounded selection quota without exposing stored filter contexts."""

from sqlalchemy import exists, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_live_authority,
)
from models.metadata_catalog_editorial_job import CatalogEditorialJob
from models.metadata_catalog_publication import CatalogPublication
from models.metadata_catalog_selection import CatalogEditorialSelection


def _unlinked():
    return (
        ~exists().where(
            CatalogEditorialJob.selection_id == CatalogEditorialSelection.id
        ),
        ~exists().where(
            CatalogPublication.selection_id == CatalogEditorialSelection.id
        ),
    )


def list_recoverable(actor_id: int, credential_id: int | None) -> list[dict]:
    with sync_session() as session:
        check_live_authority(session, actor_id, credential_id)
        stmt = select(CatalogEditorialSelection).where(
            CatalogEditorialSelection.actor_id == actor_id,
            CatalogEditorialSelection.state != "completed",
            *_unlinked(),
        )
        if credential_id is not None:
            stmt = stmt.where(CatalogEditorialSelection.credential_id == credential_id)
        rows = session.scalars(stmt.order_by(CatalogEditorialSelection.id).limit(20))
        return [
            {
                "id": row.id,
                "target": row.target,
                "namespace": row.namespace,
                "state": row.state,
                "selected_count": row.selected_count - row.excluded_count,
            }
            for row in rows
        ]


def discard_recoverable(
    actor_id: int, credential_id: int | None, selection_id: str
) -> None:
    with sync_session.begin() as session:
        if session.get_bind().dialect.name != "sqlite":
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        check_live_authority(session, actor_id, credential_id)
        selection = session.scalar(
            select(CatalogEditorialSelection)
            .where(
                CatalogEditorialSelection.id == selection_id,
                CatalogEditorialSelection.actor_id == actor_id,
            )
            .with_for_update()
        )
        if selection is None or (
            credential_id is not None and credential_id != selection.credential_id
        ):
            raise LookupError("selection_not_found")
        if (
            selection.state == "completed"
            or session.scalar(
                select(CatalogEditorialJob.id)
                .where(CatalogEditorialJob.selection_id == selection.id)
                .limit(1)
            )
            or session.scalar(
                select(CatalogPublication.id)
                .where(CatalogPublication.selection_id == selection.id)
                .limit(1)
            )
        ):
            raise EditorialSelectionChanged("selection_has_history")
        selection.state = "expired"
