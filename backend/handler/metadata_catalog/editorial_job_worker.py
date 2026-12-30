"""Revalidate, execute and undo bounded community editorial jobs."""

from uuid import uuid4

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.editorial_job_apply import apply_job_batch
from handler.metadata_catalog.editorial_job_undo import undo_job_batch
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_authority,
)
from handler.metadata_catalog.editorial_selection_preview import _calculate
from models.metadata_catalog_editorial_job import (
    CatalogEditorialJob,
    CatalogEditorialJobEvent,
)
from models.metadata_catalog_selection import CatalogEditorialSelection


def _locked(session, job_id):
    job = session.scalar(
        select(CatalogEditorialJob)
        .where(CatalogEditorialJob.id == job_id)
        .with_for_update()
    )
    if job is None:
        raise LookupError("editorial_job_not_found")
    selection = session.scalar(
        select(CatalogEditorialSelection)
        .where(CatalogEditorialSelection.id == job.selection_id)
        .with_for_update()
    )
    if selection is None:
        raise LookupError("selection_not_found")
    return job, selection


def _validation_progress(job_id: str, token: str, processed: int) -> None:
    with sync_session.begin() as session:
        job, selection = _locked(session, job_id)
        if job.state != "validating" or job.lease_token != token:
            raise EditorialSelectionChanged("editorial_job_superseded")
        check_authority(session, selection)
        job.validation_processed = processed


def _validate(job_id: str) -> bool:
    with sync_session.begin() as session:
        job, selection = _locked(session, job_id)
        if job.state in {"complete", "undone", "stale"}:
            return False
        if (
            job.state not in {"queued", "validating", "running"}
            or selection.state != "executing"
        ):
            raise EditorialSelectionChanged("editorial_job_changed")
        check_authority(session, selection)
        if (
            selection.revision != job.selection_revision
            or selection.preview_attempt != job.preview_attempt
            or selection.preview_revision != job.selection_revision
            or selection.preview_counts is None
            or selection.preview_action != job.action
        ):
            raise EditorialSelectionChanged("selection_preview_changed")
        token = str(uuid4())
        job.lease_token = token
        job.state = "validating"
        job.validation_processed = 0
        expected = dict(selection.preview_counts)
        selection_id, revision, action, attempt = (
            selection.id,
            job.selection_revision,
            job.action,
            job.preview_attempt,
        )
    counts = _calculate(
        selection_id,
        revision,
        action,
        attempt,
        expected_state="executing",
        on_progress=lambda value: _validation_progress(job_id, token, value),
    )
    with sync_session.begin() as session:
        job, selection = _locked(session, job_id)
        if job.state != "validating" or job.lease_token != token:
            raise EditorialSelectionChanged("editorial_job_superseded")
        check_authority(session, selection, lock_generation=True)
        if (
            counts != expected
            or selection.revision != revision
            or selection.preview_attempt != attempt
        ):
            raise EditorialSelectionChanged("selection_preview_changed")
        job.state = "running"
        job.lease_token = None
        job.validation_processed = counts["eligible"] + counts["excluded"]
        session.add(
            CatalogEditorialJobEvent(
                job_id=job.id, actor_id=job.actor_id, action="validated"
            )
        )
        return True


def _process(job_id: str) -> bool:
    with sync_session.begin() as session:
        if session.get_bind().dialect.name != "sqlite":
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        job, selection = _locked(session, job_id)
        if job.state != "running" or selection.state != "executing":
            return False
        check_authority(session, selection)
        if (
            selection.revision != job.selection_revision
            or selection.preview_attempt != job.preview_attempt
        ):
            raise EditorialSelectionChanged("selection_preview_changed")
        return apply_job_batch(session, job, selection)


def _undo(job_id: str) -> bool:
    with sync_session.begin() as session:
        job, selection = _locked(session, job_id)
        if job.state not in {"undo_queued", "undoing"} or selection.state != "undoing":
            return False
        job.state = "undoing"
        return undo_job_batch(session, job, selection)


def run_editorial_job(job_id: str, undo: bool = False) -> None:
    try:
        if not undo:
            with sync_session() as session:
                existing = session.get(CatalogEditorialJob, job_id)
                report_stale = existing is not None and existing.state == "stale"
            if report_stale:
                from handler.metadata_catalog.editorial_job_stale import (
                    record_stale_remainder,
                )

                record_stale_remainder(job_id)
                return
        if undo:
            while _undo(job_id):
                pass
            return
        if not _validate(job_id):
            return
        while _process(job_id):
            pass
    except EditorialSelectionChanged as error:
        if str(error) == "editorial_job_superseded":
            return
        _fail(job_id, stale=True, reason=str(error))
        if not undo:
            from handler.metadata_catalog.editorial_job_stale import (
                record_stale_remainder,
            )

            record_stale_remainder(job_id)
        raise
    except Exception:
        _fail(job_id, stale=False)
        raise


def _fail(job_id: str, *, stale: bool, reason: str = "editorial_job_changed") -> None:
    with sync_session.begin() as session:
        try:
            job, selection = _locked(session, job_id)
        except LookupError:
            return
        if job.state not in {
            "queued",
            "validating",
            "running",
            "undo_queued",
            "undoing",
        }:
            return
        job.failed_stage = job.state
        job.state = "stale" if stale else "failed"
        allowed_reasons = {
            "selection_generation_changed",
            "selection_authority_changed",
            "selection_preview_changed",
        }
        job.error_code = (
            (reason if reason in allowed_reasons else "editorial_job_changed")
            if stale
            else "editorial_job_failed"
        )
        job.lease_token = None
        if stale:
            selection.state = "completed" if job.applied_count else "stale"
        session.add(
            CatalogEditorialJobEvent(
                job_id=job.id,
                actor_id=job.actor_id,
                action="stale" if stale else "failed",
            )
        )
