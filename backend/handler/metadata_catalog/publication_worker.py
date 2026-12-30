"""Bounded, fail-closed construction of an externally signed catalog delta."""

import hashlib
import json
import logging
import re
from uuid import uuid4

from sqlalchemy import delete, func, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.editorial_namespace_revision import (
    lock_global_projection_revision,
    lock_namespace_revision,
)
from handler.metadata_catalog.editorial_selection_guard import EditorialSelectionChanged
from handler.metadata_catalog.editorial_selection_preview import _calculate
from handler.metadata_catalog.package import (
    ENTRY_MAX_COUNT,
    LINE_MAX_BYTES,
    PACKAGE_MAX_BYTES,
    CatalogManifest,
)
from handler.metadata_catalog.publication_entries import publication_entries
from handler.metadata_catalog.publisher_authority import check_publisher_authority
from models.metadata_catalog import (
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)
from models.metadata_catalog_publication import (
    CatalogPublication,
    CatalogPublicationChange,
    CatalogPublicationShard,
)
from models.metadata_catalog_selection import CatalogEditorialSelection

SHARD_BYTES = 4 * 1024 * 1024
CHANGE_BATCH = 100
logger = logging.getLogger(__name__)


def _locked(session, publication_id: str):
    job = session.scalar(
        select(CatalogPublication)
        .where(CatalogPublication.id == publication_id)
        .with_for_update()
    )
    if job is None:
        raise LookupError("publication_not_found")
    selection = session.scalar(
        select(CatalogEditorialSelection)
        .where(CatalogEditorialSelection.id == job.selection_id)
        .with_for_update()
    )
    if selection is None:
        raise LookupError("selection_not_found")
    return job, selection


def _check_current(session, job, selection, *, lock_generation: bool) -> None:
    check_publisher_authority(session, selection, lock_generation=lock_generation)
    generation = session.get(CatalogGeneration, job.generation_id)
    if (
        generation is None
        or generation.state != CatalogGenerationState.ACTIVE
        or generation.manifest_digest != job.base_manifest_digest
        or selection.id != job.selection_id
        or selection.state != "publishing"
        or selection.revision != job.selection_revision
        or selection.preview_revision != job.selection_revision
        or selection.preview_attempt != job.preview_attempt
        or selection.preview_action
        != (
            "withdrawal_preview"
            if job.kind == "evidence_withdrawal"
            else "package_preview"
        )
        or selection.package_global_revision != job.global_projection_revision
        or selection.package_namespace_revision != job.namespace_revision
    ):
        raise EditorialSelectionChanged("publication_preview_changed")
    if (
        lock_generation
        and lock_global_projection_revision(session) != job.global_projection_revision
    ):
        raise EditorialSelectionChanged("selection_sources_changed")
    if (
        lock_generation
        and lock_namespace_revision(session, job.namespace) != job.namespace_revision
    ):
        raise EditorialSelectionChanged("selection_sources_changed")


def _claim(publication_id: str):
    with sync_session.begin() as session:
        job, selection = _locked(session, publication_id)
        if job.state == "ready_unsigned":
            return None
        if job.state not in {"queued", "validating", "running"}:
            raise EditorialSelectionChanged("publication_not_retryable")
        _check_current(session, job, selection, lock_generation=True)
        token = str(uuid4())
        session.execute(
            delete(CatalogPublicationShard).where(
                CatalogPublicationShard.publication_id == job.id
            )
        )
        session.execute(
            delete(CatalogPublicationChange).where(
                CatalogPublicationChange.publication_id == job.id
            )
        )
        job.lease_token = token
        job.state = "validating"
        job.processed = 0
        job.included = 0
        job.manifest = None
        job.error_code = None
        return (
            token,
            job.selection_id,
            job.selection_revision,
            job.preview_attempt,
            dict(job.preview_counts),
        )


def _persist(
    publication_id: str,
    token: str,
    changes: list[dict],
    shard: dict | None,
    included: int,
) -> None:
    with sync_session.begin() as session:
        job, selection = _locked(session, publication_id)
        if job.lease_token != token or job.state not in {"validating", "running"}:
            raise EditorialSelectionChanged("publication_superseded")
        _check_current(session, job, selection, lock_generation=False)
        session.add_all(
            CatalogPublicationChange(publication_id=job.id, **change)
            for change in changes
        )
        if shard is not None:
            session.add(CatalogPublicationShard(publication_id=job.id, **shard))
        job.state = "running"
        job.processed += len(changes)
        job.included += included


def _complete(publication_id: str, token: str) -> None:
    with sync_session.begin() as session:
        job, selection = _locked(session, publication_id)
        if job.lease_token != token or job.state != "running":
            raise EditorialSelectionChanged("publication_superseded")
        _check_current(session, job, selection, lock_generation=True)
        if job.processed != selection.selected_count or job.included < 1:
            raise EditorialSelectionChanged("publication_membership_changed")
        from datetime import UTC, datetime

        from handler.metadata_catalog.package import format_utc_timestamp

        valid_until = session.scalar(
            select(func.min(CatalogPublicationChange.valid_until)).where(
                CatalogPublicationChange.publication_id == job.id
            )
        )
        if valid_until is not None and valid_until <= format_utc_timestamp(
            datetime.now(UTC)
        ):
            raise EditorialSelectionChanged("publication_evidence_expired")
        outcome_counts = dict(
            session.execute(
                select(CatalogPublicationChange.outcome, func.count())
                .where(CatalogPublicationChange.publication_id == job.id)
                .group_by(CatalogPublicationChange.outcome)
            ).all()
        )
        if job.kind == "evidence_withdrawal":
            if outcome_counts != {"withdrawal": 1}:
                raise EditorialSelectionChanged("publication_membership_changed")
        else:
            facts = job.preview_counts.get("package_facts") or {}
            if (
                outcome_counts.get("added", 0) != facts.get("added", 0)
                or outcome_counts.get("changed", 0) != facts.get("changed", 0)
                or outcome_counts.get("unchanged", 0) != facts.get("unchanged", 0)
                or outcome_counts.get("conflict", 0)
                + outcome_counts.get("not_approved", 0)
                != facts.get("excluded", 0)
                or outcome_counts.get("excluded_by_selection", 0)
                != selection.excluded_count
                or facts.get("unknown", 0) != 0
            ):
                raise EditorialSelectionChanged("publication_preview_changed")
        if session.scalar(
            select(CatalogRelease.id).where(
                CatalogRelease.namespace == job.namespace,
                CatalogRelease.release_id == job.release_id,
            )
        ):
            raise EditorialSelectionChanged("publication_release_exists")
        shards = session.execute(
            select(
                CatalogPublicationShard.name,
                CatalogPublicationShard.size_bytes,
                CatalogPublicationShard.digest,
                CatalogPublicationShard.entry_count,
            )
            .where(CatalogPublicationShard.publication_id == job.id)
            .order_by(CatalogPublicationShard.ordinal)
        ).all()
        if not shards:
            raise EditorialSelectionChanged("publication_no_changes")
        snapshot = job.kind == "contribution_snapshot"
        manifest = CatalogManifest(
            dataset_namespace=job.namespace,
            schema_version="2",
            release_id=job.release_id,
            release_sequence=job.release_sequence,
            mode="snapshot" if snapshot else "delta",
            base_manifest_digest=None if snapshot else job.base_manifest_digest,
            source_manifest_digest=job.base_manifest_digest if snapshot else None,
            min_app_version="1",
            max_app_version="1",
            license={},
            publisher={},
            shards=[
                {"name": name, "size_bytes": size, "digest": digest, "entries": count}
                for name, size, digest, count in shards
            ],
        )
        job.manifest = json.dumps(
            manifest.model_dump(mode="json", exclude_none=True),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        job.state = "ready_unsigned"
        job.lease_token = None
        selection.state = "ready"


def _fail(publication_id: str, token: str, error: Exception) -> None:
    with sync_session.begin() as session:
        job, selection = _locked(session, publication_id)
        if job.lease_token != token:
            return
        session.execute(
            delete(CatalogPublicationShard).where(
                CatalogPublicationShard.publication_id == job.id
            )
        )
        session.execute(
            delete(CatalogPublicationChange).where(
                CatalogPublicationChange.publication_id == job.id
            )
        )
        job.state = (
            "stale"
            if isinstance(error, (ValueError, EditorialSelectionChanged))
            else "failed"
        )
        code = str(error)
        job.error_code = (
            code
            if isinstance(error, ValueError)
            and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", code)
            else "publication_failed"
        )
        job.lease_token = None
        selection.state = "stale" if job.state == "stale" else "ready"


def _fail_unclaimed(publication_id: str, error: Exception) -> None:
    with sync_session.begin() as session:
        job, selection = _locked(session, publication_id)
        if job.state not in {"queued", "validating", "running"}:
            return
        job.state = "stale" if isinstance(error, ValueError) else "failed"
        code = str(error)
        job.error_code = (
            code
            if isinstance(error, ValueError)
            and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", code)
            else "publication_failed"
        )
        job.lease_token = None
        selection.state = "stale" if job.state == "stale" else "ready"


def run_publication(publication_id: str) -> None:
    try:
        claim = _claim(publication_id)
    except Exception as error:
        try:
            _fail_unclaimed(publication_id, error)
        except Exception:
            logger.error("Could not record publication failure")
        return
    if claim is None:
        return
    token, selection_id, revision, attempt, expected = claim
    try:
        with sync_session() as lookup:
            recorded_job = lookup.get(CatalogPublication, publication_id)
            if recorded_job is None:
                raise LookupError("publication_not_found")
            withdrawal = recorded_job.kind == "evidence_withdrawal"
            snapshot = recorded_job.kind == "contribution_snapshot"
        if not withdrawal:
            counts = _calculate(
                selection_id,
                revision,
                "package_preview",
                attempt,
                expected_state="publishing",
            )
            if counts != expected:
                raise EditorialSelectionChanged("publication_preview_changed")
        with sync_session() as session:
            isolation = (
                "SERIALIZABLE"
                if session.get_bind().dialect.name == "sqlite"
                else "REPEATABLE READ"
            )
            session.connection(execution_options={"isolation_level": isolation})
            selection = session.get(CatalogEditorialSelection, selection_id)
            if selection is None:
                raise LookupError("selection_not_found")
            changes: list[dict] = []
            content = bytearray()
            shard_entries = total_bytes = ordinal = 0

            def flush_changes():
                nonlocal changes
                if changes:
                    _persist(publication_id, token, changes, None, 0)
                    changes = []

            def flush_shard():
                nonlocal content, shard_entries, ordinal, changes
                if not content:
                    flush_changes()
                    return
                ordinal += 1
                shard = {
                    "ordinal": ordinal,
                    "name": f"entries-{ordinal:05d}.jsonl",
                    "digest": hashlib.sha256(content).hexdigest(),
                    "entry_count": shard_entries,
                    "size_bytes": len(content),
                    "content": bytes(content),
                }
                _persist(publication_id, token, changes, shard, shard_entries)
                changes, content, shard_entries = [], bytearray(), 0

            entries = 0
            if withdrawal:
                from handler.metadata_catalog.publication_withdrawal_entry import (
                    withdrawal_entry,
                )

                snapshot_job = session.get(CatalogPublication, publication_id)
                if snapshot_job is None:
                    raise LookupError("publication_not_found")
                source = iter([withdrawal_entry(session, snapshot_job)])
            elif snapshot:
                from handler.metadata_catalog.publication_snapshot_entries import (
                    snapshot_publication_entries,
                )

                source = snapshot_publication_entries(session, selection)
            else:
                source = publication_entries(session, selection)
            for entry, group_changes in source:
                if len(changes) + len(group_changes) > CHANGE_BATCH and changes:
                    flush_changes()
                changes.extend(group_changes)
                if entry is not None:
                    line = (
                        json.dumps(
                            entry.model_dump(mode="json"),
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ).encode("utf-8")
                        + b"\n"
                    )
                    if len(line) > LINE_MAX_BYTES or len(line) > SHARD_BYTES:
                        raise ValueError("publication_entry_too_large")
                    if len(content) + len(line) > SHARD_BYTES:
                        flush_shard()
                    content.extend(line)
                    shard_entries += 1
                    entries += 1
                    total_bytes += len(line)
                    if entries > ENTRY_MAX_COUNT or total_bytes > PACKAGE_MAX_BYTES:
                        raise ValueError("publication_package_too_large")
            if content or changes:
                flush_shard()
        _complete(publication_id, token)
    except Exception as error:
        try:
            _fail(publication_id, token, error)
        except Exception:
            logger.error("Could not record publication failure")
