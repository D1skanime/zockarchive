"""Bounded, run-local exclusion of a subtree the operator deferred."""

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
    path = work.relative_path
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
    session.flush()
    return "pending", 0
