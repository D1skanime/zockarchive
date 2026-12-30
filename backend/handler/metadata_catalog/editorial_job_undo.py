"""Withdraw unchanged tasks from one editorial job in bounded batches."""

from sqlalchemy import select

from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata_catalog.editorial_selection_guard import check_authority
from handler.metadata_catalog.editorial_selection_pages import BATCH_SIZE
from models.metadata_catalog_editorial_job import (
    CatalogEditorialJobEvent,
    CatalogEditorialJobResult,
    CatalogEditorialTask,
)


def undo_job_batch(session, job, selection) -> bool:
    check_authority(session, selection, check_generation=False)
    generation = _active_generation(session, selection.namespace, lock=True)
    generation_changed = (
        generation is None
        or generation.id != selection.generation_id
        or generation.community_projection_version != selection.projection_version
    )
    results = list(
        session.scalars(
            select(CatalogEditorialJobResult)
            .where(
                CatalogEditorialJobResult.job_id == job.id,
                CatalogEditorialJobResult.source_key > job.cursor_key,
                CatalogEditorialJobResult.outcome == "applied",
                CatalogEditorialJobResult.undo_outcome.is_(None),
            )
            .order_by(CatalogEditorialJobResult.source_key)
            .limit(BATCH_SIZE)
        ).all()
    )
    task_ids = [item.task_id for item in results if item.task_id is not None]
    tasks = (
        {
            task.id: task
            for task in session.scalars(
                select(CatalogEditorialTask)
                .where(CatalogEditorialTask.id.in_(task_ids))
                .order_by(CatalogEditorialTask.id)
                .with_for_update()
            ).all()
        }
        if task_ids
        else {}
    )
    for item in results:
        task = tasks.get(item.task_id)
        if generation_changed:
            item.undo_outcome = "generation_changed"
            job.undo_conflicts += 1
        elif (
            task is None
            or task.job_id != job.id
            or task.state != "active"
            or task.revision != item.task_revision
        ):
            item.undo_outcome = "conflict"
            job.undo_conflicts += 1
        else:
            task.state = "withdrawn"
            task.revision += 1
            item.undo_outcome = "undone"
        job.undo_processed += 1
    if results:
        job.cursor_key = results[-1].source_key
    if len(results) < BATCH_SIZE:
        job.state = "undone"
        selection.state = "completed"
        session.add(
            CatalogEditorialJobEvent(
                job_id=job.id, actor_id=job.actor_id, action="undo_completed"
            )
        )
        return False
    return True
