"""Create, inspect and resume audited community editorial jobs."""

from uuid import uuid4

from sqlalchemy import select

from handler.auth.permissions import resolve_permissions
from handler.database.base_handler import sync_session
from handler.metadata.learning.review_selection_guard import permission_digest
from handler.metadata_catalog.editorial_selection import owned_selection
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_authority,
)
from models.metadata_catalog_editorial_job import (
    CatalogEditorialJob,
    CatalogEditorialJobEvent,
    CatalogEditorialJobResult,
)
from models.metadata_catalog_selection import CatalogEditorialSelection
from models.user import User


def job_response(job: CatalogEditorialJob) -> dict:
    return {
        key: getattr(job, key)
        for key in (
            "id",
            "selection_id",
            "action",
            "state",
            "total_count",
            "processed_count",
            "validation_processed",
            "applied_count",
            "conflict_count",
            "excluded_count",
            "undo_processed",
            "undo_conflicts",
            "error_code",
            "created_at",
        )
    }


def _owned_job(
    session, job_id, actor_id, credential_id, *, lock=True, check_generation=False
):
    statement = select(CatalogEditorialJob).where(
        CatalogEditorialJob.id == job_id, CatalogEditorialJob.actor_id == actor_id
    )
    if lock:
        statement = statement.with_for_update()
    job = session.scalar(statement)
    if job is None:
        raise LookupError("editorial_job_not_found")
    selection = owned_selection(
        session,
        job.selection_id,
        actor_id,
        credential_id,
        lock=lock,
        check_generation=check_generation,
    )
    return job, selection


def confirm_job(
    actor_id: int,
    credential_id: int | None,
    selection_id: str,
    expected_revision: int,
    preview_attempt: int,
) -> dict:
    with sync_session.begin() as session:
        selection = owned_selection(
            session, selection_id, actor_id, credential_id, check_generation=False
        )
        job = session.scalar(
            select(CatalogEditorialJob).where(
                CatalogEditorialJob.selection_id == selection.id,
                CatalogEditorialJob.preview_attempt == preview_attempt,
            )
        )
        if job is not None:
            if job.selection_revision != expected_revision:
                raise EditorialSelectionChanged("selection_preview_changed")
            return job_response(job)
        check_authority(session, selection)
        if (
            selection.state != "ready"
            or selection.revision != expected_revision
            or selection.preview_revision != expected_revision
            or selection.preview_attempt != preview_attempt
            or selection.preview_counts is None
            or not selection.preview_action
        ):
            raise EditorialSelectionChanged("selection_preview_changed")
        if selection.preview_action not in {"reserve_review", "translation_assignment"}:
            raise EditorialSelectionChanged("selection_action_not_executable")
        if selection.preview_counts.get("eligible", 0) <= 0:
            raise EditorialSelectionChanged("selection_empty")
        job = CatalogEditorialJob(
            id=str(uuid4()),
            selection_id=selection.id,
            actor_id=actor_id,
            selection_revision=selection.revision,
            preview_attempt=selection.preview_attempt,
            action=selection.preview_action,
            state="queued",
            cursor_id=0,
            cursor_key="",
            total_count=selection.selected_count,
            processed_count=0,
            validation_processed=0,
            applied_count=0,
            conflict_count=0,
            excluded_count=0,
            undo_processed=0,
            undo_conflicts=0,
        )
        session.add(job)
        session.flush()
        session.add(
            CatalogEditorialJobEvent(
                job_id=job.id, actor_id=actor_id, action="confirmed"
            )
        )
        selection.state = "executing"
        return job_response(job)


def get_job(actor_id: int, credential_id: int | None, job_id: str) -> dict:
    with sync_session.begin() as session:
        job, _ = _owned_job(session, job_id, actor_id, credential_id, lock=False)
        return job_response(job)


def list_jobs(actor_id: int, credential_id: int | None, after: str, limit: int) -> dict:
    with sync_session.begin() as session:
        actor = session.get(User, actor_id)
        if actor is None or not actor.enabled:
            raise LookupError("editorial_actor_not_found")
        digest = permission_digest(resolve_permissions(actor, session=session))
        rows = list(
            session.scalars(
                select(CatalogEditorialJob)
                .join(
                    CatalogEditorialSelection,
                    CatalogEditorialSelection.id == CatalogEditorialJob.selection_id,
                )
                .where(
                    CatalogEditorialJob.actor_id == actor_id,
                    CatalogEditorialSelection.credential_id == credential_id,
                    CatalogEditorialSelection.permission_digest == digest,
                    CatalogEditorialJob.id > after,
                )
                .order_by(CatalogEditorialJob.id)
                .limit(limit + 1)
            ).all()
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "items": [job_response(job) for job in rows],
            "next_after": rows[-1].id if more else None,
        }


def retry_job(actor_id: int, credential_id: int | None, job_id: str) -> dict:
    with sync_session.begin() as session:
        job, _ = _owned_job(session, job_id, actor_id, credential_id)
        if job.state == "failed" and job.failed_stage in {
            "queued",
            "validating",
            "running",
            "undo_queued",
            "undoing",
        }:
            job.state = (
                "undo_queued"
                if job.failed_stage in {"undo_queued", "undoing"}
                else "queued"
            )
            job.failed_stage = None
            job.error_code = None
            session.add(
                CatalogEditorialJobEvent(
                    job_id=job.id, actor_id=actor_id, action="retry"
                )
            )
        elif job.state == "stale" and job.processed_count < job.total_count:
            pass
        elif job.state not in {
            "queued",
            "validating",
            "running",
            "undo_queued",
            "undoing",
        }:
            raise EditorialSelectionChanged("editorial_job_not_retryable")
        session.flush()
        return job_response(job)


def start_undo(actor_id: int, credential_id: int | None, job_id: str) -> dict:
    with sync_session.begin() as session:
        job, selection = _owned_job(session, job_id, actor_id, credential_id)
        if job.state in {"undo_queued", "undoing", "undone"}:
            return job_response(job)
        if job.state not in {"complete", "stale", "failed"}:
            raise EditorialSelectionChanged("editorial_job_not_finished")
        job.state = "undo_queued"
        job.cursor_id = 0
        job.cursor_key = ""
        job.error_code = None
        job.failed_stage = None
        selection.state = "undoing"
        session.add(
            CatalogEditorialJobEvent(
                job_id=job.id, actor_id=actor_id, action="undo_requested"
            )
        )
        session.flush()
        return job_response(job)


def list_job_results(
    actor_id: int, credential_id: int | None, job_id: str, after: str, limit: int
) -> dict:
    with sync_session.begin() as session:
        job, _ = _owned_job(session, job_id, actor_id, credential_id, lock=False)
        rows = list(
            session.scalars(
                select(CatalogEditorialJobResult)
                .where(
                    CatalogEditorialJobResult.job_id == job.id,
                    CatalogEditorialJobResult.source_key > after,
                )
                .order_by(CatalogEditorialJobResult.source_key)
                .limit(limit + 1)
            ).all()
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "items": [
                {
                    key: getattr(item, key)
                    for key in (
                        "source_key",
                        "source_label",
                        "expected_revision",
                        "outcome",
                        "reason",
                        "undo_outcome",
                    )
                }
                for item in rows
            ],
            "next_after": rows[-1].source_key if more else None,
        }


def list_job_events(
    actor_id: int, credential_id: int | None, job_id: str, after_id: int, limit: int
) -> dict:
    with sync_session.begin() as session:
        job, _ = _owned_job(session, job_id, actor_id, credential_id, lock=False)
        rows = list(
            session.scalars(
                select(CatalogEditorialJobEvent)
                .where(
                    CatalogEditorialJobEvent.job_id == job.id,
                    CatalogEditorialJobEvent.id > after_id,
                )
                .order_by(CatalogEditorialJobEvent.id)
                .limit(limit + 1)
            ).all()
        )
        more = len(rows) > limit
        rows = rows[:limit]
        return {
            "items": [
                {
                    key: getattr(item, key)
                    for key in ("id", "actor_id", "action", "created_at")
                }
                for item in rows
            ],
            "next_after_id": rows[-1].id if more else None,
        }


def fail_job_enqueue(job_id: str) -> None:
    with sync_session.begin() as session:
        job = session.scalar(
            select(CatalogEditorialJob)
            .where(CatalogEditorialJob.id == job_id)
            .with_for_update()
        )
        if job is not None and job.state in {"queued", "undo_queued"}:
            job.failed_stage = job.state
            job.state = "failed"
            job.error_code = "editorial_job_queue_unavailable"
            session.add(
                CatalogEditorialJobEvent(
                    job_id=job.id, actor_id=job.actor_id, action="queue_failed"
                )
            )
