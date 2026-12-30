"""Locally scoped review evidence for fully observed file-only folders."""

import json
from dataclasses import dataclass

from sqlalchemy import select

from decorators.database import begin_session
from handler.scan_folder_decisions import save_folder_decision
from handler.scan_folder_directory_choices import save_directory_choice
from handler.scan_folder_inventory import CLASSIFIER_VERSION
from handler.scan_folder_inventory_store import lock_run
from handler.scan_inventory_contracts import InventoryEvidence
from handler.storage.read_context import MappingReadContext
from models.scan_folder_inventory import FolderInventoryWork
from models.storage import PlatformStorageMapping


@dataclass(frozen=True, slots=True)
class FolderReview:
    work_id: int
    relative_path: str
    reason: str
    entry_count: int


@begin_session
def list_folder_inventory_reviews(
    mapping_id, revision, actor_id, run_id, generation, *, after=0, session=None
):
    if type(after) is not int or after < 0:
        raise ValueError("invalid_inventory_cursor")
    context = MappingReadContext(mapping_id, revision)
    mapping = context.validate()
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    rows = session.scalars(
        select(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "pending_review",
            FolderInventoryWork.decision_context.is_not(None),
            FolderInventoryWork.id > after,
        )
        .order_by(FolderInventoryWork.id)
        .limit(256)
    )
    result = tuple(
        FolderReview(
            row.id,
            row.relative_path,
            row.reason or "uncertain",
            json.loads(row.decision_context)["count"],
        )
        for row in rows
    )
    context.boundary()
    return result


@begin_session
def confirm_folder_inventory_review(
    mapping_id, revision, actor_id, run_id, generation, work_id, choice, *, session=None
):
    """Bind a local choice to observed evidence; a new run rechecks it."""
    if choice not in {"collection", "single_game", "revoked"}:
        raise ValueError("invalid_folder_decision")
    context = MappingReadContext(mapping_id, revision)
    mapping = context.validate()
    locked = session.scalar(
        select(PlatformStorageMapping)
        .where(PlatformStorageMapping.id == mapping_id)
        .with_for_update()
    )
    if locked is None or not locked.active or locked.version != revision:
        raise ValueError("inventory_mapping_changed")
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    work = session.scalar(
        select(FolderInventoryWork).where(
            FolderInventoryWork.id == work_id,
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "pending_review",
        )
    )
    if work is None or not work.decision_context:
        raise ValueError("folder_evidence_incomplete")
    state = json.loads(work.decision_context)
    if (
        choice != "revoked"
        and state.get("reason") == "independent_or_overlapping_descriptor_groups"
    ):
        raise ValueError("folder_descriptor_groups_conflict")
    if choice == "single_game" and not (run.scope or work.relative_path):
        raise ValueError("platform_root_cannot_be_game")
    if choice == "collection" and (
        state.get("platform_slug") in {"ps3", "pc", "win", "windows"}
        or not (state["primary"] or state["directories"])
        or any(state[key] for key in ("descriptors", "disc", "non_independent"))
    ):
        raise ValueError("folder_grouping_conflict")
    evidence = InventoryEvidence(
        digest=state.get("listing_digest") or work.subtree_digest,
        entry_count=state["count"],
        complete=True,
        classifier_version=run.classifier_version,
    )
    save = save_directory_choice if state["directories"] else save_folder_decision
    extra = (
        {"reconfirm": work.reason == "confirmed_subtree_changed"}
        if state["directories"]
        else {}
    )
    result = save(
        mapping_id,
        revision,
        work.relative_path,
        evidence,
        choice,
        actor_id,
        session=session,
        **extra,
    )
    context.boundary()
    return result is not None
