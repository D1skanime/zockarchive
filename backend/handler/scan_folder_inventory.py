"""Transaction boundaries for private mapping-bound inventory checkpoints.

This service never declares a subtree complete: descendant validation and
publication remain separate steps.
Callers must enforce the scan permission before creating or resuming a run.
"""

import json
import os
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from decorators.database import begin_session, scan_shared_writer
from handler.scan_folder_cartridges import INDEPENDENT_CARTRIDGES, SINGLE_ROOT_SOURCES
from handler.scan_folder_inventory_children import ready_parent, resolve_parent
from handler.scan_folder_inventory_choices import (
    apply_existing_choice,
    prepare_choice_revalidation,
    prepare_specialized_choice,
)
from handler.scan_folder_inventory_classify import classify_page
from handler.scan_folder_inventory_deferred import defer_page
from handler.scan_folder_inventory_descriptors import descriptor_step
from handler.scan_folder_inventory_expand import expand_page
from handler.scan_folder_inventory_fingerprint import fingerprint_page, leaf_digest
from handler.scan_folder_inventory_listing import observe_page
from handler.scan_folder_inventory_pc import begin_pc_probe, count_evidence_page
from handler.scan_folder_inventory_ps3 import prepare_ps3
from handler.scan_folder_inventory_revalidate import revalidate_page
from handler.scan_folder_inventory_store import (
    checkpoint,
    create_run,
    decision_watermark,
    lock_run,
)
from handler.scan_folder_inventory_validation import start_validation, validate_one_page
from handler.storage.read_context import MappingReadContext
from models.scan_folder_inventory import FolderInventoryWork
from models.storage import PlatformStorageMapping

# Changes to structural classification invalidate both run and decision evidence.
CLASSIFIER_VERSION = 5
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
@scan_shared_writer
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
    context = MappingReadContext(mapping_id, revision, session=session)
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
@scan_shared_writer
def continue_folder_inventory(
    mapping_id, revision, actor_id, run_id, generation, *, session=None
):
    """Advance bounded pages and checkpoint them in the caller's transaction."""
    context = MappingReadContext(mapping_id, revision, session=session)
    mapping = context.validate()
    locked = session.scalar(
        select(PlatformStorageMapping)
        .where(PlatformStorageMapping.id == mapping_id)
        .options(
            selectinload(PlatformStorageMapping.platform),
            selectinload(PlatformStorageMapping.storage_root),
        )
        .with_for_update()
    )
    if locked is None or not locked.active or locked.version != revision:
        raise ValueError("inventory_mapping_changed")
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    if decision_watermark(session, mapping_id) != run.decision_watermark:
        run.status = "refresh_required"
        run.complete = False
        checkpoint(run)
        session.flush()
        context.boundary()
        return InventoryContinuation(run.id, run.generation, run.status, False, 0)
    if run.status not in {"pending", "revalidating"} or run.complete:
        raise ValueError("inventory_run_not_resumable")
    observed = 0
    added_work = 0
    quota = _state_quota()
    status = "pending"
    platform_slug = mapping.platform.slug
    extensions = INDEPENDENT_CARTRIDGES.get(platform_slug, frozenset())
    for _ in range(MAX_WORK_PER_CALL):
        if run.status == "revalidating":
            outcome = validate_one_page(session, context, run)
            observed += 256
            if (
                outcome not in {"pending", "validated_local", "pending_finalization"}
                or observed >= MAX_OBSERVED_PER_CALL
            ):
                status = outcome
                break
            continue
        work = session.scalar(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status == "pending",
                FolderInventoryWork.state.in_(
                    (
                        "listing",
                        "deferring",
                        "classify",
                        "expand",
                        "descriptor",
                        "evidence_count",
                        "fingerprint",
                        "revalidate",
                    )
                ),
            )
            .order_by(
                (FolderInventoryWork.state != "deferring"), FolderInventoryWork.id
            )
            .limit(1)
        )
        if work is None:
            parent = ready_parent(session, run.id)
            if parent is not None:
                resolve_parent(session, run, parent)
                session.flush()
                continue
            if start_validation(session, run):
                continue
            status = "review_or_validation_required"
            break
        if work.state == "deferring":
            outcome, added = defer_page(
                session, run, work, page_size=min(256, MAX_WORK_PER_CALL - added_work)
            )
            added_work += added
        elif work.state == "listing":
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
        elif work.state == "classify":
            platform_root = not run.scope and not work.relative_path
            primary = extensions | (
                SINGLE_ROOT_SOURCES.get(platform_slug, frozenset())
                if platform_root
                else frozenset()
            )
            outcome = classify_page(
                session,
                run,
                work,
                platform_slug,
                primary,
                extensions,
                platform_root=platform_root,
            )
            if outcome != "pending":
                state = json.loads(work.signature)
                root = (
                    not run.scope
                    and not work.relative_path
                    and not any(
                        state[key]
                        for key in ("other", "descriptors", "disc", "non_independent")
                    )
                )
                safe_probe = outcome == "inspect_children" and not any(
                    state[key]
                    for key in ("other", "descriptors", "disc", "non_independent")
                )
                ps3_candidate = (
                    outcome == "specialized"
                    and platform_slug == "ps3"
                    and bool(run.scope or work.relative_path)
                )
                ps3_result = (
                    prepare_ps3(session, context, run, work) if ps3_candidate else None
                )
                ps3_container = (
                    ps3_result == "absent"
                    and state["directories"]
                    and not (state["other"] or state["descriptors"])
                )
                if ps3_result == "game":
                    pass
                elif (
                    not root
                    and (outcome == "inspect_children" or ps3_result == "absent")
                    and prepare_specialized_choice(session, run, work)
                ):
                    pass
                elif outcome == "collection" or root or safe_probe or ps3_container:
                    state["force_collection"] = root or outcome == "collection"
                    work.signature = json.dumps(state, separators=(",", ":"))
                    work.state = "expand"
                    work.status = "pending"
                elif (
                    outcome == "specialized"
                    and platform_slug in {"pc", "win", "windows"}
                    and prepare_specialized_choice(session, run, work)
                ):
                    pass
                elif (
                    outcome == "specialized"
                    and platform_slug in {"pc", "win", "windows"}
                    and not state["descriptors"]
                    and (run.scope or work.relative_path)
                ):
                    begin_pc_probe(work)
                elif (
                    outcome == "specialized"
                    and state["descriptors"]
                    and platform_slug not in {"ps3", "pc", "win", "windows"}
                ):
                    work.state = "descriptor"
                    work.status = "pending"
                elif work.status == "pending_review":
                    prepare_choice_revalidation(work)
            outcome = "pending"
        elif work.state == "descriptor":
            if MAX_OBSERVED_PER_CALL - observed < 128:
                break
            descriptor_step(session, context, run, work)
            if work.status == "pending_review":
                if not work.subtree_digest:
                    work.subtree_digest = leaf_digest(work.observed_digest)
                prepare_choice_revalidation(work)
            observed += 128
            outcome = "pending"
        elif work.state == "evidence_count":
            outcome = count_evidence_page(session, run, work)
        elif work.state == "fingerprint":
            outcome = fingerprint_page(session, run, work)
        elif work.state == "revalidate":
            page_size = min(256, MAX_OBSERVED_PER_CALL - observed)
            outcome = revalidate_page(session, context, run, work, page_size=page_size)
            observed += page_size
            if outcome == "validated_local":
                apply_existing_choice(session, run, work)
                outcome = "pending"
        else:
            outcome, added = expand_page(
                session,
                run,
                work,
                quota=quota,
                page_size=min(256, MAX_WORK_PER_CALL - added_work),
            )
            added_work += added
        if (
            outcome != "pending"
            or observed >= MAX_OBSERVED_PER_CALL
            or added_work >= MAX_WORK_PER_CALL
        ):
            status = outcome
            break
    context.boundary()
    checkpoint(run)
    session.flush()
    return InventoryContinuation(run.id, run.generation, status, run.complete, observed)
