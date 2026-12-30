"""Incrementally verify local descriptor-owned game groups.

Nested references require evidence for their entire containing subtree.
No descriptor content is stored in the inventory database.
"""

import json
from pathlib import PurePosixPath

from sqlalchemy import select

from exceptions.storage_exceptions import StorageResolutionError
from handler.scan_collection_policy import digest_path
from handler.scan_folder_classification import MAX_REFERENCES, _descriptor_group
from handler.scan_folder_inventory_fingerprint import leaf_digest
from models.scan_folder_inventory import FolderInventoryObservation, FolderInventoryWork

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
        groups = state.get("descriptor_groups", [])
        groups.append({"root": row.relative_path, "members": sorted(group)})
        if sum(len(item["members"]) for item in groups) > 1024:
            return _review(work, state, "descriptor_reference_limit")
        state["descriptor_groups"] = groups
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
    if not union:
        return _review(work, state, "invalid_or_unreadable_descriptor")
    groups = state.get("descriptor_groups", [])
    maximal = [
        g
        for g in groups
        if not any(set(g["members"]) < set(other["members"]) for other in groups)
    ]
    if len(maximal) > 1:
        members: set[str] = set()
        for group in maximal:
            current = set(group["members"])
            if members & current:
                return _review(
                    work, state, "independent_or_overlapping_descriptor_groups"
                )
            members.update(current)
        if state["directories"] or verify_group(
            session, run, work, state, 0, allow_extra=True
        ):
            return _review(work, state, "independent_or_overlapping_descriptor_groups")
        if len(union) != state["count"]:
            return _review(work, state, "possible_multidisc")
        work.state = work.classification = "collection"
        work.status = "classified"
        work.reason = "verified_descriptor_collections"
        work.subtree_digest = leaf_digest(work.observed_digest)
        work.decision_context = json.dumps(
            {"descriptor_groups": maximal}, separators=(",", ":")
        )
        return "classified"
    if not (run.scope or work.relative_path):
        if state["directories"] or verify_group(session, run, work, state, 0):
            return _review(work, state, "platform_root_requires_complete_group")
        work.state = work.classification = "collection"
        work.status = "classified"
        work.reason = "verified_descriptor_collections"
        work.subtree_digest = leaf_digest(work.observed_digest)
        work.decision_context = json.dumps(
            {"descriptor_groups": maximal}, separators=(",", ":")
        )
        return "classified"
    if state["directories"]:
        state["force_descriptor"] = True
        work.state = "expand"
        work.signature = json.dumps(state, separators=(",", ":"))
        return "pending"
    reason = verify_group(session, run, work, state, 0)
    if reason:
        return _review(work, state, reason)
    work.state = work.classification = "single_game"
    work.status = "classified"
    work.reason = "verified_descriptor_group"
    work.subtree_digest = leaf_digest(work.observed_digest)
    state["reason"] = work.reason
    work.signature = json.dumps(state, separators=(",", ":"))
    return "classified"


def verify_group(session, run, work, state, descendant_files, *, allow_extra=False):
    union = set(state.get("descriptor_union", ()))
    observed_count = state["count"] - state["directories"] + descendant_files
    if len(union) > observed_count or (
        not allow_extra and len(union) != observed_count
    ):
        return "mixed_descriptor_group"
    for path in union:
        parent = PurePosixPath(path).parent.as_posix()
        if parent == ".":
            parent = ""
        owner = session.scalar(
            select(FolderInventoryWork).where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.path_digest == digest_path(parent),
            )
        )
        if owner is None or owner.relative_path != parent:
            return "descriptor_member_not_observed"
        row = session.scalar(
            select(FolderInventoryObservation).where(
                FolderInventoryObservation.work_id == owner.id,
                FolderInventoryObservation.path_digest == digest_path(path),
            )
        )
        if row is None or row.relative_path != path or row.kind != "file":
            return "descriptor_member_not_observed"
    return None


def _review(work, state, reason):
    work.state = work.classification = "uncertain"
    work.status = "pending_review"
    work.reason = reason
    state["reason"] = reason
    work.signature = json.dumps(state, separators=(",", ":"))
    return "pending_review"
