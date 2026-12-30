"""Transaction boundaries for private mapping-bound inventory checkpoints.

This service only advances listing pages. It never declares a subtree complete:
classification, descendant validation, and publication are separate steps.
Callers must enforce the scan permission before creating or resuming a run.
"""

import os
from dataclasses import dataclass

from sqlalchemy import select

from decorators.database import begin_session
from handler.scan_folder_inventory_listing import observe_page
from handler.scan_folder_inventory_store import checkpoint, create_run, lock_run
from handler.storage.read_context import MappingReadContext
from models.scan_folder_inventory import FolderInventoryWork

CLASSIFIER_VERSION = 1
MAX_OBSERVED_PER_CALL = 2048
MAX_WORK_PER_CALL = 1000
DEFAULT_STATE_QUOTA = 100_000


def _state_quota():
    value = os.getenv("ZA_FOLDER_INVENTORY_STATE_QUOTA", str(DEFAULT_STATE_QUOTA))
    try:
        quota = int(value)
    except ValueError:
        raise ValueError("invalid_inventory_state_quota") from None
    if not 1 <= quota <= 10_000_000:
        raise ValueError("invalid_inventory_state_quota")
    return quota


@dataclass(frozen=True, slots=True)
class InventoryContinuation:
    run_id: str
    generation: int
    status: str
    complete: bool
    observed: int


@begin_session
def begin_folder_inventory(
    mapping_id,
    revision,
    actor_id,
    scope,
    *,
    baseline_id=None,
    baseline_generation=None,
    session=None,
):
    context = MappingReadContext(mapping_id, revision)
    mapping = context.validate()
    run = create_run(
        session,
        mapping,
        actor_id,
        scope,
        CLASSIFIER_VERSION,
        quota=_state_quota(),
        baseline_id=baseline_id,
        baseline_generation=baseline_generation,
    )
    context.boundary()
    return InventoryContinuation(run.id, run.generation, run.status, False, 0)


@begin_session
def continue_folder_inventory(
    mapping_id, revision, actor_id, run_id, generation, *, session=None
):
    """Advance bounded pages and checkpoint them in the caller's transaction."""
    context = MappingReadContext(mapping_id, revision)
    mapping = context.validate()
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    if run.status != "pending" or run.complete:
        raise ValueError("inventory_run_not_resumable")
    observed = 0
    quota = _state_quota()
    status = "pending"
    for _ in range(MAX_WORK_PER_CALL):
        work = session.scalar(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status == "pending",
                FolderInventoryWork.state == "listing",
            )
            .order_by(FolderInventoryWork.id)
            .limit(1)
        )
        if work is None:
            status = "classification_required"
            break
        previous = run.entry_count
        outcome = observe_page(
            session,
            context,
            run,
            work,
            quota=quota,
            page_size=min(256, MAX_OBSERVED_PER_CALL - observed),
        )
        observed += run.entry_count - previous
        if outcome != "pending" or observed >= MAX_OBSERVED_PER_CALL:
            status = outcome
            break
    context.boundary()
    checkpoint(run)
    session.flush()
    return InventoryContinuation(run.id, run.generation, status, False, observed)
