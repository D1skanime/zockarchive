"""Record unprocessed selection members after an editorial job turns stale."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.editorial_selection_pages import BATCH_SIZE
from models.metadata_catalog import CatalogEntry
from models.metadata_catalog_editorial_job import (
    CatalogEditorialJob,
    CatalogEditorialJobResult,
)
from models.metadata_catalog_selection import (
    CatalogEditorialConflictSelectionItem,
    CatalogEditorialSelection,
    CatalogEditorialSelectionItem,
)


def record_stale_remainder(job_id: str) -> None:
    """Commit bounded outcome pages; repeating after interruption is idempotent."""
    while True:
        with sync_session.begin() as session:
            job = session.scalar(
                select(CatalogEditorialJob)
                .where(CatalogEditorialJob.id == job_id)
                .with_for_update()
            )
            if (
                job is None
                or job.state != "stale"
                or job.processed_count >= job.total_count
            ):
                return
            selection = session.get(
                CatalogEditorialSelection, job.selection_id, with_for_update=True
            )
            if selection is None:
                return
            conflict = selection.target == "conflict"
            model = (
                CatalogEditorialConflictSelectionItem
                if conflict
                else CatalogEditorialSelectionItem
            )
            column = model.source_key if conflict else model.source_id
            cursor = job.cursor_key if conflict else job.cursor_id
            members = list(
                session.scalars(
                    select(model)
                    .where(model.selection_id == selection.id, column > cursor)
                    .order_by(column)
                    .limit(BATCH_SIZE)
                )
            )
            catalog_ids = {}
            if selection.target == "catalog" and members:
                catalog_ids = dict(
                    session.execute(
                        select(CatalogEntry.id, CatalogEntry.catalog_id).where(
                            CatalogEntry.generation_id == selection.generation_id,
                            CatalogEntry.id.in_([item.source_id for item in members]),
                        )
                    ).all()
                )
            for item in members:
                source = item.source_key if conflict else item.source_id
                source_key = str(catalog_ids.get(source, source))
                session.add(
                    CatalogEditorialJobResult(
                        job_id=job.id,
                        source_key=source_key,
                        source_label=source_key,
                        expected_revision=item.expected_revision,
                        outcome="excluded" if item.excluded else "skipped_stale",
                        reason=None if item.excluded else job.error_code,
                    )
                )
                job.processed_count += 1
                if item.excluded:
                    job.excluded_count += 1
                else:
                    job.conflict_count += 1
            if members:
                if conflict:
                    job.cursor_key = members[-1].source_key
                else:
                    job.cursor_id = members[-1].source_id
            if len(members) < BATCH_SIZE:
                return
