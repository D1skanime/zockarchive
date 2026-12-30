"""Persist one bounded directory page without granting completeness or reuse."""

import json
import stat
from pathlib import PurePosixPath

from sqlalchemy import select

from exceptions.storage_exceptions import StorageResolutionError
from handler.filesystem.storage_policy import StorageOperation
from handler.scan_collection_policy import digest_path
from handler.scan_folder_inventory_evidence import entry_evidence
from handler.scan_folder_inventory_quota import reserve_rows
from models.scan_folder_inventory import FolderInventoryObservation

PAGE_SIZE = 256


def observe_page(
    session, context, run, work, *, quota: int, page_size: int = PAGE_SIZE
):
    """Checkpoint a page in the caller's transaction; stale pages fail closed.

    The caller must serialize the run, enforce its per-invocation budgets and
    validate the mapping before and after observation. This is only a listing
    primitive, not subtree freshness or a scan-ready inventory.
    """
    if work.run_id != run.id or work.status != "pending" or work.state != "listing":
        raise ValueError("invalid_inventory_work")
    if type(quota) is not int or quota < 1:
        raise ValueError("invalid_inventory_quota")
    if type(page_size) is not int or not 1 <= page_size <= PAGE_SIZE:
        raise ValueError("invalid_inventory_page_size")
    signature = tuple(json.loads(work.signature)) if work.signature else None
    try:
        with context.open(StorageOperation.SCAN, work.relative_path) as directory:
            page = directory.scan_page(
                work.cursor, signature=signature, max_entries=page_size
            )
    except (OSError, StorageResolutionError):
        work.status = "refresh_required"
        run.status = "refresh_required"
        run.complete = False
        return "unreadable_directory"
    if page.reason:
        work.status = "refresh_required"
        run.status = "refresh_required"
        run.complete = False
        return page.reason
    paths = []
    for entry in page.entries:
        path = (PurePosixPath(work.relative_path) / entry.name).as_posix()
        if len(path) > 700:
            work.status = "refresh_required"
            run.status = "refresh_required"
            run.complete = False
            return "path_too_long"
        try:
            evidence = (
                entry_evidence(context, path, entry.metadata)
                if stat.S_ISREG(entry.metadata.st_mode)
                else json.dumps(
                    [
                        entry.metadata.st_dev,
                        entry.metadata.st_ino,
                        entry.metadata.st_mode,
                        entry.metadata.st_size,
                        entry.metadata.st_mtime_ns,
                        entry.metadata.st_ctime_ns,
                        None,
                    ],
                    separators=(",", ":"),
                )
            )
        except (OSError, ValueError, StorageResolutionError):
            work.status = "refresh_required"
            run.status = "refresh_required"
            run.complete = False
            return "unreadable_or_changed_evidence"
        paths.append((entry, path, digest_path(path), evidence))
    hashes = [item[2] for item in paths]
    prior = (
        session.scalar(
            select(FolderInventoryObservation.id)
            .where(
                FolderInventoryObservation.work_id == work.id,
                FolderInventoryObservation.path_digest.in_(hashes),
            )
            .limit(1)
        )
        if hashes
        else None
    )
    if prior is not None:
        work.status = "refresh_required"
        run.status = "refresh_required"
        run.complete = False
        return "duplicate_listing_entry"
    if not reserve_rows(session, len(paths), quota):
        run.status = "quota_exceeded"
        run.complete = False
        return "quota_exceeded"
    for entry, path, path_hash, evidence in paths:
        metadata = entry.metadata
        session.add(
            FolderInventoryObservation(
                work_id=work.id,
                relative_path=path,
                path_digest=path_hash,
                kind="directory" if stat.S_ISDIR(metadata.st_mode) else "file",
                evidence=evidence,
            )
        )
    run.entry_count += len(page.entries)
    work.signature = json.dumps(page.signature, separators=(",", ":"))
    if page.next_cookie is None:
        work.state = (
            "evidence_count" if work.classification == "evidence_only" else "classify"
        )
        work.cursor = 0
        work.signature = (
            json.dumps({"evidence_only": True}, separators=(",", ":"))
            if work.classification == "evidence_only"
            else None
        )
    else:
        work.cursor = page.next_cookie
    run.status = "pending"
    run.complete = False
    session.flush()
    return "pending"
