"""Resolve a container only after its bounded child observations finish."""

import json

from sqlalchemy import case, func, select
from sqlalchemy.orm import aliased

from handler.scan_folder_inventory_descriptors import verify_group
from handler.scan_folder_inventory_fingerprint import leaf_digest, start_fingerprint
from models.scan_folder_inventory import FolderInventoryWork


def ready_parent(session, run_id):
    child = aliased(FolderInventoryWork)
    unfinished = (
        select(child.id)
        .where(
            child.run_id == FolderInventoryWork.run_id,
            child.parent_digest == FolderInventoryWork.path_digest,
            child.status.in_(("pending", "waiting_children")),
        )
        .exists()
    )
    return session.scalar(
        select(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run_id,
            FolderInventoryWork.status == "waiting_children",
            ~unfinished,
        )
        .order_by(FolderInventoryWork.id)
        .limit(1)
    )


def resolve_parent(session, run, work):
    if work.run_id != run.id or work.status != "waiting_children":
        raise ValueError("invalid_inventory_work")
    counts = session.execute(
        select(
            func.count(),
            func.sum(
                case(
                    (~FolderInventoryWork.status.in_(("classified", "deferred")), 1),
                    else_=0,
                )
            ),
            func.sum(case((FolderInventoryWork.state == "collection", 1), else_=0)),
            func.sum(
                case((FolderInventoryWork.reason == "ps3_game_marker", 1), else_=0)
            ),
            func.sum(FolderInventoryWork.installer_count),
            func.sum(FolderInventoryWork.payload_count),
            func.sum(FolderInventoryWork.subtree_entries),
            func.sum(case((FolderInventoryWork.subtree_digest.is_(None), 1), else_=0)),
        ).where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.parent_digest == work.path_digest,
            FolderInventoryWork.status != "deferred",
        )
    ).one()
    (
        total,
        unresolved,
        child_collections,
        verified_ps3_games,
        installers,
        payload,
        child_entries,
        missing_digest,
    ) = (int(value or 0) for value in counts)
    state = json.loads(work.signature)
    deferred_children = session.scalar(
        select(func.count())
        .select_from(FolderInventoryWork)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.parent_digest == work.path_digest,
            FolderInventoryWork.status == "deferred",
        )
    )
    work.subtree_entries = (
        state.get("evidence_count", state.get("count", 0)) + child_entries
    )
    if state.get("evidence_only") or state.get("force_pc"):
        work.installer_count = state.get("installer_count", 0) + installers
        work.payload_count = state.get("payload_count", 0) + payload
    if unresolved:
        work.state = "uncertain"
        work.status = "pending_review"
        state["reason"] = "unresolved_child_structure"
    elif state.get("evidence_only"):
        work.state = "evidence_only"
        work.status = "classified"
        state["reason"] = "game_subtree_evidence"
    elif state.get("force_local_game"):
        work.state = "single_game"
        work.status = "classified"
        state["reason"] = "local_confirmed_single_game"
    elif state.get("force_game"):
        work.state = "single_game"
        work.status = "classified"
        state["reason"] = "ps3_game_marker"
    elif state.get("force_descriptor"):
        reason = verify_group(session, run, work, state, installers + payload)
        work.state = "uncertain" if reason else "single_game"
        work.status = "pending_review" if reason else "classified"
        state["reason"] = reason or "verified_descriptor_group"
    elif state.get("force_pc"):
        if (
            state.get("installer_count") == 1
            and work.installer_count == 1
            and (work.payload_count or 0) > 0
        ):
            work.state = "single_game"
            work.status = "classified"
            state["reason"] = "pc_installer_payload"
        else:
            work.state = "uncertain"
            work.status = "pending_review"
            state["reason"] = "pc_structure_requires_review"
    elif state.get("force_collection") or (
        state["primary"] + total >= 2
        or (total == 1 and child_collections == 1)
        or (verified_ps3_games and deferred_children)
    ):
        work.state = "collection"
        work.status = "classified"
        state["reason"] = (
            "local_confirmed_collection"
            if state.get("local_choice_collection")
            else (
                "single_root_source"
                if state.get("reason") == "single_root_source"
                else "verified_child_structure"
            )
        )
    else:
        work.state = "uncertain"
        work.status = "pending_review"
        state["reason"] = "insufficient_child_structure"
    if work.status == "pending_review" and work.observed_digest:
        review = dict(state)
        review["listing_digest"] = leaf_digest(work.observed_digest)
        work.decision_context = json.dumps(review, separators=(",", ":"))
    work.signature = json.dumps(state, separators=(",", ":"))
    work.classification = work.state
    work.reason = state["reason"]
    if work.status == "classified":
        start_fingerprint(work, state)
    elif work.status == "pending_review" and not missing_digest:
        start_fingerprint(work, state, final_status="pending_review")
