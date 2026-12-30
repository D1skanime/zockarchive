"""Persist bounded directory work for an explicitly traversable container."""

import json

from sqlalchemy import select

from handler.scan_folder_inventory_quota import reserve_rows
from models.scan_folder_inventory import FolderInventoryObservation, FolderInventoryWork


def expand_page(session, run, work, *, quota, page_size):
    if work.run_id != run.id or work.state != "expand" or work.status != "pending":
        raise ValueError("invalid_inventory_work")
    if type(page_size) is not int or not 1 <= page_size <= 256:
        raise ValueError("invalid_inventory_page_size")
    state = json.loads(work.signature)
    last = state.get("expand_last", "")
    rows = list(
        session.scalars(
            select(FolderInventoryObservation)
            .where(
                FolderInventoryObservation.work_id == work.id,
                FolderInventoryObservation.kind == "directory",
                FolderInventoryObservation.path_digest > last,
            )
            .order_by(FolderInventoryObservation.path_digest)
            .limit(page_size)
        )
    )
    if not reserve_rows(session, len(rows), quota):
        run.status = "quota_exceeded"
        run.complete = False
        return "quota_exceeded", 0
    for row in rows:
        session.add(
            FolderInventoryWork(
                run_id=run.id,
                relative_path=row.relative_path,
                path_digest=row.path_digest,
                parent_digest=work.path_digest,
                state="listing",
                status="pending",
                cursor=0,
                classification=(
                    "evidence_only"
                    if state.get("evidence_only")
                    or state.get("force_game")
                    or state.get("force_local_game")
                    or state.get("force_pc")
                    or state.get("force_descriptor")
                    else None
                ),
            )
        )
        state["expand_last"] = row.path_digest
    run.item_count += len(rows)
    work.signature = json.dumps(state, separators=(",", ":"))
    if len(rows) < page_size:
        work.state = "waiting_children"
        work.status = "waiting_children"
    session.flush()
    return "pending", len(rows)
