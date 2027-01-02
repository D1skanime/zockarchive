"""Private checkpoint storage for mapping-bound folder inventory.

These operations do not confer filesystem access or authorize reconciliation.
The caller must revalidate the mapping and complete all freshness checks.
"""

from datetime import timedelta
from secrets import token_hex

from sqlalchemy import delete, func, select
from sqlalchemy.orm import selectinload

from handler.filesystem.storage_resolver import normalize_relative_path
from handler.scan_collection_policy import digest_path, mapping_binding
from handler.scan_folder_inventory_quota import release_rows, reserve_rows
from models.base import utc_now
from models.scan_folder_decision import ScanFolderDecision, ScanFolderDecisionEvent
from models.scan_folder_inventory import (
    FolderInventoryObservation,
    FolderInventoryRun,
    FolderInventoryWork,
)
from models.storage import PlatformStorageMapping

INACTIVITY = timedelta(hours=24)
MAX_ACTIVE_RUNS = 4


def create_run(
    session,
    mapping,
    actor_id: int,
    scope: str,
    classifier_version: int,
    *,
    quota: int,
    baseline_id: str | None = None,
    baseline_generation: int | None = None,
):
    """Create an opaque run while serializing the per-mapping admission limit."""
    scope = normalize_relative_path(scope, allow_root=True)
    if len(scope) > 700 or type(actor_id) is not int or actor_id < 1:
        raise ValueError("invalid_inventory_scope_or_actor")
    if type(classifier_version) is not int or classifier_version < 1:
        raise ValueError("invalid_classifier_version")
    locked = session.scalar(
        select(PlatformStorageMapping)
        .where(PlatformStorageMapping.id == mapping.id)
        .options(
            selectinload(PlatformStorageMapping.platform),
            selectinload(PlatformStorageMapping.storage_root),
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if locked is None or not locked.active or locked.version != mapping.version:
        raise ValueError("inventory_mapping_changed")
    if mapping_binding(locked) != mapping_binding(mapping):
        raise ValueError("inventory_mapping_changed")
    watermark = decision_watermark(session, mapping.id)
    binding = mapping_binding(mapping)
    baseline = None
    if baseline_id is not None or baseline_generation is not None:
        if baseline_id is None or baseline_generation is None:
            raise ValueError("invalid_inventory_baseline")
        baseline = lock_run(
            session,
            baseline_id,
            baseline_generation,
            actor_id,
            locked,
            classifier_version,
        )
        if (
            watermark != baseline.decision_watermark
            or baseline.scope != scope
            or not baseline.complete
            or baseline.status != "complete"
        ):
            raise ValueError("invalid_inventory_baseline")
    now = utc_now()
    count = session.scalar(
        select(func.count())
        .select_from(FolderInventoryRun)
        .where(
            FolderInventoryRun.actor_id == actor_id,
            FolderInventoryRun.mapping_id == mapping.id,
            FolderInventoryRun.mapping_revision == mapping.version,
            FolderInventoryRun.binding_digest == binding,
            FolderInventoryRun.classifier_version == classifier_version,
            FolderInventoryRun.decision_watermark == watermark,
            FolderInventoryRun.expires_at > now,
            FolderInventoryRun.status.in_(("pending", "revalidating")),
        )
    )
    if count >= MAX_ACTIVE_RUNS:
        raise ValueError("inventory_run_limit")
    if not reserve_rows(session, 2, quota):
        raise ValueError("quota_exceeded")
    run = FolderInventoryRun(
        id=token_hex(32),
        actor_id=actor_id,
        mapping_id=mapping.id,
        mapping_revision=mapping.version,
        binding_digest=binding,
        scope=scope,
        classifier_version=classifier_version,
        decision_watermark=watermark,
        baseline_run_id=baseline.id if baseline is not None else None,
        baseline_generation=baseline.generation if baseline is not None else None,
        status="pending",
        generation=1,
        entry_count=0,
        item_count=1,
        complete=False,
        expires_at=now + INACTIVITY,
    )
    session.add(run)
    session.add(
        FolderInventoryWork(
            run_id=run.id,
            relative_path=scope,
            path_digest=digest_path(scope),
            parent_digest=None,
            state="listing",
            status="pending",
            cursor=0,
            signature=None,
            observed_digest=None,
        )
    )
    session.flush()
    return run


def lock_run(session, run_id, generation, actor_id, mapping, classifier_version):
    """Reject stale, expired or differently bound continuation capabilities."""
    run = session.scalar(
        select(FolderInventoryRun)
        .where(FolderInventoryRun.id == run_id)
        .with_for_update()
    )
    now = utc_now()
    if run is None:
        raise ValueError("inventory_run_unavailable")
    # Some database drivers return naive UTC timestamps.
    expires = run.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=now.tzinfo)
    if (
        expires <= now
        or run.actor_id != actor_id
        or run.mapping_id != mapping.id
        or run.mapping_revision != mapping.version
        or not mapping.active
        or run.binding_digest != mapping_binding(mapping)
        or run.classifier_version != classifier_version
        or run.generation != generation
    ):
        raise ValueError("inventory_run_unavailable")
    return run


def checkpoint(run):
    """Invalidate the old continuation only after its work is ready to commit."""
    run.generation += 1
    run.expires_at = utc_now() + INACTIVITY


def delete_expired_batch(session, *, limit=100):
    """Delete at most one expired run and a bounded page of its stored rows."""
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("invalid_inventory_cleanup_limit")
    run = session.scalar(
        select(FolderInventoryRun)
        .where(FolderInventoryRun.expires_at <= utc_now())
        .order_by(FolderInventoryRun.expires_at)
        .with_for_update()
        .limit(1)
    )
    if run is None:
        return 0
    work_ids = list(
        session.scalars(
            select(FolderInventoryWork.id)
            .where(FolderInventoryWork.run_id == run.id)
            .limit(limit)
        )
    )
    if not work_ids:
        release_rows(session, 1)
        session.delete(run)
        return 1
    observations = list(
        session.scalars(
            select(FolderInventoryObservation.id)
            .where(FolderInventoryObservation.work_id.in_(work_ids))
            .limit(limit)
        )
    )
    if observations:
        release_rows(session, len(observations))
        session.execute(
            delete(FolderInventoryObservation).where(
                FolderInventoryObservation.id.in_(observations)
            )
        )
        return len(observations)
    release_rows(session, len(work_ids))
    session.execute(
        delete(FolderInventoryWork).where(FolderInventoryWork.id.in_(work_ids))
    )
    return len(work_ids)


def decision_watermark(session, mapping_id):
    """Change on any local operator decision for this mapping."""
    value = session.scalar(
        select(func.max(ScanFolderDecisionEvent.id))
        .join(
            ScanFolderDecision,
            ScanFolderDecision.id == ScanFolderDecisionEvent.decision_id,
        )
        .where(ScanFolderDecision.mapping_id == mapping_id)
    )
    return value or 0
