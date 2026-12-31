"""Count installer and payload evidence in bounded persisted pages."""

import hashlib
import json
from pathlib import PurePosixPath

from sqlalchemy import select

from models.scan_folder_inventory import FolderInventoryObservation


def begin_pc_probe(work):
    state = json.loads(work.signature)
    state["force_pc"] = True
    work.state = "evidence_count"
    work.status = "pending"
    work.signature = json.dumps(state, separators=(",", ":"))


def count_evidence_page(session, run, work):
    if (
        work.run_id != run.id
        or work.state != "evidence_count"
        or work.status != "pending"
    ):
        raise ValueError("invalid_inventory_work")
    state = json.loads(work.signature)
    rows = list(
        session.scalars(
            select(FolderInventoryObservation)
            .where(
                FolderInventoryObservation.work_id == work.id,
                FolderInventoryObservation.path_digest > state.get("evidence_last", ""),
            )
            .order_by(FolderInventoryObservation.path_digest)
            .limit(256)
        )
    )
    for row in rows:
        state["evidence_count"] = state.get("evidence_count", 0) + 1
        state["evidence_digest"] = hashlib.sha256(
            (
                state.get("evidence_digest", "")
                + row.path_digest
                + row.kind
                + row.evidence
            ).encode()
        ).hexdigest()
        if row.kind == "file":
            if PurePosixPath(row.relative_path).suffix.lower() in {".exe", ".msi"}:
                state["installer_count"] = state.get("installer_count", 0) + 1
            else:
                state["payload_count"] = state.get("payload_count", 0) + 1
        state["evidence_last"] = row.path_digest
    if len(rows) < 256:
        work.subtree_entries = state.get("evidence_count", 0)
        work.observed_digest = (
            state.get("evidence_digest") or hashlib.sha256(b"").hexdigest()
        )
        work.installer_count = state.get("installer_count", 0)
        work.payload_count = state.get("payload_count", 0)
        work.state = "expand"
    work.signature = json.dumps(state, separators=(",", ":"))
    return "pending"
