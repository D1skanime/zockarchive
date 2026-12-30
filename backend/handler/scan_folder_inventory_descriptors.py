"""Incrementally verify a single local descriptor-owned game group.

Nested descriptor references require a separate subtree inventory and remain
pending review. No descriptor content is stored in the inventory database.
"""

import json
from pathlib import PurePosixPath

from sqlalchemy import select

from exceptions.storage_exceptions import StorageResolutionError
from handler.scan_collection_policy import digest_path
from handler.scan_folder_classification import MAX_REFERENCES, _descriptor_group
from models.scan_folder_inventory import FolderInventoryObservation

_DESCRIPTORS = frozenset({".m3u", ".cue", ".gdi"})


def descriptor_step(session, context, run, work):
    if work.run_id != run.id or work.state != "descriptor" or work.status != "pending":
        raise ValueError("invalid_inventory_work")
    state = json.loads(work.signature)
    rows = list(
        session.scalars(
            select(FolderInventoryObservation)
            .where(
                FolderInventoryObservation.work_id == work.id,
                FolderInventoryObservation.path_digest
                > state.get("descriptor_last", ""),
            )
            .order_by(FolderInventoryObservation.path_digest)
            .limit(256)
        )
    )
    for row in rows:
        state["descriptor_last"] = row.path_digest
        if (
            row.kind != "file"
            or PurePosixPath(row.relative_path).suffix.lower() not in _DESCRIPTORS
        ):
            continue
        try:
            group = _descriptor_group(context, row.relative_path)
        except (OSError, ValueError, UnicodeError, StorageResolutionError):
            return _review(work, state, "invalid_or_unreadable_descriptor")
        parent = PurePosixPath(work.relative_path)
        if any(PurePosixPath(path).parent != parent for path in group):
            return _review(work, state, "nested_descriptor_reference")
        union = set(state.get("descriptor_union", ())) | group
        if len(union) > MAX_REFERENCES:
            return _review(work, state, "descriptor_reference_limit")
        largest = set(state.get("descriptor_largest", ()))
        if len(group) > len(largest):
            largest = group
        state["descriptor_union"] = sorted(union)
        state["descriptor_largest"] = sorted(largest)
        work.signature = json.dumps(state, separators=(",", ":"))
        return "pending"
    if len(rows) == 256:
        work.signature = json.dumps(state, separators=(",", ":"))
        return "pending"
    union = set(state.get("descriptor_union", ()))
    if not union or union != set(state.get("descriptor_largest", ())):
        return _review(work, state, "independent_or_overlapping_descriptor_groups")
    if len(union) != state["count"]:
        return _review(work, state, "mixed_descriptor_group")
    for path in union:
        row = session.scalar(
            select(FolderInventoryObservation).where(
                FolderInventoryObservation.work_id == work.id,
                FolderInventoryObservation.path_digest == digest_path(path),
            )
        )
        if row is None or row.relative_path != path or row.kind != "file":
            return _review(work, state, "descriptor_member_not_observed")
    work.state = work.classification = "single_game"
    work.status = "classified"
    work.reason = "verified_descriptor_group"
    state["reason"] = work.reason
    work.signature = json.dumps(state, separators=(",", ":"))
    return "classified"


def _review(work, state, reason):
    work.state = work.classification = "uncertain"
    work.status = "pending_review"
    work.reason = reason
    state["reason"] = reason
    work.signature = json.dumps(state, separators=(",", ":"))
    return "pending_review"
