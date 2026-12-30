"""Expire abandoned selections without deleting job or publication history."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, exists, or_, select

from handler.database.base_handler import sync_session
from models.metadata_catalog_editorial_job import CatalogEditorialJob
from models.metadata_catalog_publication import CatalogPublication
from models.metadata_catalog_selection import (
    CatalogEditorialConflictSelectionItem,
    CatalogEditorialSelection,
    CatalogEditorialSelectionItem,
)

RETENTION_DAYS = 7
CLEANUP_BATCH = 500


def cleanup_selection_batch() -> bool:
    """Commit at most one bounded membership deletion; return whether work was found."""
    cutoff = datetime.now(UTC) - timedelta(days=RETENTION_DAYS)
    with sync_session.begin() as session:
        if session.get_bind().dialect.name != "sqlite":
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        selection = session.scalar(
            select(CatalogEditorialSelection)
            .where(
                or_(
                    CatalogEditorialSelection.state == "expired",
                    (CatalogEditorialSelection.state.in_(("ready", "failed", "stale")))
                    & (CatalogEditorialSelection.updated_at < cutoff),
                ),
                ~exists().where(
                    CatalogEditorialJob.selection_id == CatalogEditorialSelection.id
                ),
                ~exists().where(
                    CatalogPublication.selection_id == CatalogEditorialSelection.id
                ),
            )
            .order_by(
                CatalogEditorialSelection.updated_at, CatalogEditorialSelection.id
            )
            .limit(1)
            .with_for_update()
        )
        if selection is None:
            return False
        # Confirmation locks this selection too. Recheck linked history after
        # acquiring the lock so a concurrent confirmation cannot be cascaded.
        if session.scalar(
            select(CatalogEditorialJob.id)
            .where(CatalogEditorialJob.selection_id == selection.id)
            .limit(1)
        ) or session.scalar(
            select(CatalogPublication.id)
            .where(CatalogPublication.selection_id == selection.id)
            .limit(1)
        ):
            return True
        selection.state = "expired"
        model = (
            CatalogEditorialConflictSelectionItem
            if selection.target == "conflict"
            else CatalogEditorialSelectionItem
        )
        key = model.source_key if selection.target == "conflict" else model.source_id
        keys = list(
            session.scalars(
                select(key)
                .where(model.selection_id == selection.id)
                .order_by(key)
                .limit(CLEANUP_BATCH)
            )
        )
        if keys:
            session.execute(
                delete(model).where(model.selection_id == selection.id, key.in_(keys))
            )
        else:
            session.delete(selection)
        return True
