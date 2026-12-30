"""Incremental conservative classification over persisted listing evidence.

This stage only resolves simple file-only folders. Descriptors, special
platforms, child directories and mixed evidence require further inspection.
The result is advisory until every relevant subtree has been revalidated.
"""

import hashlib
import json
import re
from pathlib import PurePosixPath
from typing import Any

from sqlalchemy import select

from handler.scan_folder_inventory_fingerprint import leaf_digest
from models.scan_folder_inventory import FolderInventoryObservation

PAGE_SIZE = 256
_DISC = re.compile(r"(?i)\b(?:disc|disk|cd)\s*\d+\b")
_SPECIAL = frozenset({".m3u", ".cue", ".gdi"})


def classify_page(
    session,
    run,
    work,
    platform_slug,
    primary_extensions,
    independent_extensions,
    *,
    platform_root=False
):
    """Consume at most one stored page, retaining no file contents in state."""
    if work.run_id != run.id or work.state != "classify" or work.status != "pending":
        raise ValueError("invalid_inventory_work")
    extensions = sorted(
        {
            ext.lower() if ext.startswith(".") else "." + ext.lower()
            for ext in primary_extensions
        }
    )
    independent = sorted(
        {
            ext.lower() if ext.startswith(".") else "." + ext.lower()
            for ext in independent_extensions
        }
    )
    if not set(independent).issubset(extensions):
        raise ValueError("invalid_independent_extensions")
    contract = hashlib.sha256(
        json.dumps(
            [platform_slug, extensions, independent], separators=(",", ":")
        ).encode()
    ).hexdigest()
    state: dict[str, Any] = (
        json.loads(work.signature)
        if work.signature
        else {
            "contract": contract,
            "platform_slug": platform_slug,
            "platform_root": platform_root,
            "primary": 0,
            "other": 0,
            "directories": 0,
            "descriptors": 0,
            "non_independent": 0,
            "disc": False,
            "count": 0,
            "digest": "",
            "last": "",
        }
    )
    if state["contract"] != contract:
        raise ValueError("inventory_classifier_changed")
    rows = list(
        session.scalars(
            select(FolderInventoryObservation)
            .where(
                FolderInventoryObservation.work_id == work.id,
                FolderInventoryObservation.path_digest > state["last"],
            )
            .order_by(FolderInventoryObservation.path_digest)
            .limit(PAGE_SIZE)
        )
    )
    for row in rows:
        suffix = PurePosixPath(row.relative_path).suffix.lower()
        if row.kind == "directory":
            state["directories"] += 1
        elif suffix in _SPECIAL:
            state["descriptors"] += 1
        elif suffix in extensions:
            state["primary"] += 1
            state["non_independent"] += suffix not in independent
            state["disc"] = state["disc"] or bool(
                _DISC.search(PurePosixPath(row.relative_path).stem)
            )
        else:
            state["other"] += 1
        state["digest"] = hashlib.sha256(
            (state["digest"] + row.path_digest + row.kind + row.evidence).encode()
        ).hexdigest()
        state["count"] += 1
        state["last"] = row.path_digest
    if len(rows) == PAGE_SIZE:
        work.signature = json.dumps(state, separators=(",", ":"))
        return "pending"
    work.observed_digest = state["digest"] or hashlib.sha256(b"").hexdigest()
    work.subtree_entries = state["count"]
    reason = _outcome(state, platform_slug)
    work.state = reason[0]
    work.classification = reason[0]
    work.reason = reason[1]
    work.status = (
        "classified" if reason[0] in {"collection", "single_game"} else "pending_review"
    )
    if reason[0] == "single_game" or (
        reason[0] == "uncertain" and not state["directories"]
    ):
        work.subtree_digest = leaf_digest(work.observed_digest)
    state["reason"] = reason[1]
    work.signature = json.dumps(state, separators=(",", ":"))
    return reason[0]


def _outcome(state, platform_slug):
    if (
        state.get("platform_root")
        and state["count"] == 1
        and state["primary"] == 1
        and state["non_independent"] == 1
        and not state["disc"]
    ):
        return "collection", "single_root_source"
    if platform_slug in {"ps3", "pc", "win", "windows"} or state["descriptors"]:
        return "specialized", "specialized_group_evidence_required"
    if state["directories"]:
        return "inspect_children", "child_structure_required"
    if state["other"] or state["disc"]:
        return "uncertain", "mixed_or_multidisc_evidence"
    if state["primary"] >= 1 and state["non_independent"] == 0:
        return "collection", "independent_platform_files"
    if state["primary"] == 1:
        return "single_game", "one_primary_file"
    return "uncertain", "insufficient_or_groupable_evidence"
