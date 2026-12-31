"""Combine immutable local observations and child digests in bounded pages."""

import hashlib
import json

from sqlalchemy import select

from models.scan_folder_inventory import FolderInventoryWork


def leaf_digest(local_digest):
    if not local_digest:
        raise ValueError("inventory_local_digest_missing")
    return hashlib.sha256(local_digest.encode()).hexdigest()


def start_fingerprint(work, state, *, final_status="classified"):
    state["fingerprint_digest"] = leaf_digest(work.observed_digest)
    state["fingerprint_last"] = ""
    state["fingerprint_status"] = final_status
    work.state = "fingerprint"
    work.status = "pending"
    work.signature = json.dumps(state, separators=(",", ":"))


def fingerprint_page(session, run, work):
    if work.run_id != run.id or work.state != "fingerprint" or work.status != "pending":
        raise ValueError("invalid_inventory_work")
    state = json.loads(work.signature)
    rows = list(
        session.scalars(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.parent_digest == work.path_digest,
                FolderInventoryWork.status != "deferred",
                FolderInventoryWork.path_digest > state["fingerprint_last"],
            )
            .order_by(FolderInventoryWork.path_digest)
            .limit(256)
        )
    )
    for child in rows:
        if (
            child.status not in {"classified", "pending_review"}
            or not child.subtree_digest
        ):
            raise ValueError("inventory_child_fingerprint_unavailable")
        state["fingerprint_digest"] = hashlib.sha256(
            (
                state["fingerprint_digest"] + child.path_digest + child.subtree_digest
            ).encode()
        ).hexdigest()
        state["fingerprint_last"] = child.path_digest
    if len(rows) < 256:
        if not work.classification:
            raise ValueError("inventory_classification_missing")
        work.subtree_digest = state["fingerprint_digest"]
        work.state = work.classification
        work.status = state["fingerprint_status"]
        choice = state.get("directory_choice")
        if (
            choice
            and not choice["pending_tree"]
            and (
                work.subtree_digest != choice["expected_digest"]
                or work.subtree_entries != choice["expected_entries"]
            )
        ):
            work.state = work.classification = "uncertain"
            work.status = "pending_review"
            work.reason = "confirmed_subtree_changed"
    work.signature = json.dumps(state, separators=(",", ":"))
    return "pending"
