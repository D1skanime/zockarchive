"""Bounded freshness coverage before a private inventory can be sealed.

Coverage is not an atomic filesystem snapshot. Callers must recheck relevant
evidence before publication because a read-only source can change at any time.
"""

import json

from sqlalchemy import func, select

from handler.scan_folder_directory_choices import (
    activate_directory_choice,
    get_directory_choice_hint,
)
from handler.scan_folder_inventory_revalidate import revalidate_page
from handler.scan_inventory_contracts import InventoryEvidence
from models.scan_folder_inventory import FolderInventoryWork


def start_validation(session, run):
    unfinished = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            ~FolderInventoryWork.status.in_(("classified", "deferred")),
        )
    )
    count = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
        )
    )
    if unfinished or count != run.item_count or not count:
        return False
    run.status = "revalidating"
    run.complete = False
    return True


def validate_one_page(session, context, run):
    """Advance one page and report when all stored work has local coverage."""
    if run.status != "revalidating" or run.complete:
        raise ValueError("invalid_inventory_validation")
    work = session.scalar(
        select(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "pending",
            FolderInventoryWork.state == "revalidate",
        )
        .order_by(FolderInventoryWork.id)
        .limit(1)
    )
    if work is None:
        work = session.scalar(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status == "classified",
            )
            .order_by(FolderInventoryWork.id)
            .limit(1)
        )
        if work is not None:
            work.state = "revalidate"
            work.status = "pending"
            work.cursor = 0
            work.signature = None
    if work is not None:
        return revalidate_page(session, context, run, work)
    validated = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "validated",
        )
    )
    deferred = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "deferred",
        )
    )
    if validated + deferred != run.item_count:
        run.status = "refresh_required"
        return "refresh_required"
    pending_choice = session.scalar(
        select(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.choice_pending.is_(True),
            FolderInventoryWork.status == "validated",
        )
        .order_by(FolderInventoryWork.id)
        .limit(1)
    )
    if pending_choice is not None:
        state = json.loads(pending_choice.decision_context)
        evidence = InventoryEvidence(
            digest=state["listing_digest"],
            entry_count=state["count"],
            complete=True,
            classifier_version=run.classifier_version,
        )
        hint = get_directory_choice_hint(
            run.mapping_id,
            run.mapping_revision,
            pending_choice.relative_path,
            evidence,
            session=session,
        )
        expected = (
            "collection"
            if pending_choice.classification == "collection"
            else "single_game"
        )
        if hint is None or hint.choice != expected:
            run.status = "refresh_required"
            return "refresh_required"
        if hint.pending_tree:
            try:
                activate_directory_choice(
                    run.mapping_id,
                    run.mapping_revision,
                    pending_choice.relative_path,
                    state["listing_digest"],
                    pending_choice.subtree_digest,
                    pending_choice.subtree_entries,
                    classifier_version=run.classifier_version,
                    session=session,
                )
            except ValueError:
                run.status = "refresh_required"
                return "refresh_required"
        elif (
            hint.tree_digest != pending_choice.subtree_digest
            or hint.tree_entries != pending_choice.subtree_entries
        ):
            run.status = "refresh_required"
            return "refresh_required"
        pending_choice.choice_pending = False
        session.flush()
        return "pending_finalization"
    run.status = "complete"
    run.complete = True
    return "complete"
