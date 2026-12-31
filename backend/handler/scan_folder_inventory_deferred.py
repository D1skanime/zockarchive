"""Bounded, run-local exclusion of a subtree the operator deferred."""

import json
from pathlib import PurePosixPath

from sqlalchemy import select

from handler.scan_collection_policy import digest_path
from models.scan_folder_inventory import FolderInventoryWork


def start_deferral(run, work):
    if work.status != "pending_review":
        raise ValueError("inventory_case_unavailable")
    work.state = "deferring"
    work.status = "pending"
    run.status = "pending"
    run.complete = False


def resume_partial_collection(session, run, work, state):
    """Apply this explicit choice only to the already observed partial tree."""
    if work.status != "pending_review" or run.complete or not state["directories"]:
        return False
    prefix = work.relative_path.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    deferred = session.scalar(
        select(FolderInventoryWork.id)
        .where(
            FolderInventoryWork.run_id == run.id,
            FolderInventoryWork.status == "deferred",
            FolderInventoryWork.relative_path.like(prefix + "/%", escape="!"),
        )
        .limit(1)
    )
    if deferred is None:
        return False
    state["force_collection"] = True
    state.pop("local_choice_collection", None)
    state.pop("directory_choice", None)
    state.pop("force_local_game", None)
    work.signature = json.dumps(state, separators=(",", ":"))
    work.choice_pending = False
    work.status = "waiting_children"
    run.status = "pending"
    run.complete = False
    _resume_ancestors(session, run, work.relative_path)
    session.flush()
    return True


def _resume_ancestors(session, run, path):
    while path != run.scope:
        parent = str(PurePosixPath(path).parent)
        path = "" if parent == "." else parent
        ancestor = session.scalar(
            select(FolderInventoryWork).where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.path_digest == digest_path(path),
                FolderInventoryWork.relative_path == path,
            )
        )
        if ancestor is None:
            raise ValueError("inventory_refresh_required")
        if (
            ancestor.status == "pending_review"
            and ancestor.reason == "unresolved_child_structure"
        ):
            ancestor.status = "waiting_children"


def defer_page(session, run, work, *, page_size):
    prefix = work.relative_path.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    query = select(FolderInventoryWork).where(
        FolderInventoryWork.run_id == run.id,
        FolderInventoryWork.id != work.id,
        FolderInventoryWork.status != "deferred",
    )
    if prefix:
        query = query.where(
            FolderInventoryWork.relative_path.like(prefix + "/%", escape="!")
        )
    rows = list(
        session.scalars(query.order_by(FolderInventoryWork.id).limit(page_size))
    )
    for row in rows:
        row.status = "deferred"
    if rows:
        session.flush()
        return "pending", len(rows)
    work.status = "deferred"
    _resume_ancestors(session, run, work.relative_path)
    session.flush()
    return "pending", 0
