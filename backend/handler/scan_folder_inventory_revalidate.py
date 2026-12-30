"""Revalidate persisted directory observations one bounded page at a time.

Successful local validation is not a subtree or scan completeness guarantee.
The run coordinator must validate every descendant before allowing reuse.
"""

import json
import stat
from pathlib import PurePosixPath
from typing import Any

from sqlalchemy import func, select

from exceptions.storage_exceptions import StorageResolutionError
from handler.filesystem.storage_policy import StorageOperation
from handler.scan_collection_policy import digest_path
from handler.scan_folder_inventory_evidence import entry_evidence
from models.scan_folder_inventory import FolderInventoryObservation


def revalidate_page(session, context, run, work, *, page_size=256):
    if work.run_id != run.id or work.status != "pending" or work.state != "revalidate":
        raise ValueError("invalid_inventory_work")
    if type(page_size) is not int or not 1 <= page_size <= 256:
        raise ValueError("invalid_inventory_page_size")
    progress: dict[str, Any] = (
        json.loads(work.signature) if work.signature else {"seen": 0}
    )
    signature = progress.get("signature")
    try:
        with context.open(StorageOperation.SCAN, work.relative_path) as directory:
            page = directory.scan_page(
                work.cursor,
                signature=tuple(signature) if signature else None,
                max_entries=page_size,
            )
        if page.reason:
            return _invalid(run, work, page.reason)
        for entry in page.entries:
            path = (PurePosixPath(work.relative_path) / entry.name).as_posix()
            row = session.scalar(
                select(FolderInventoryObservation).where(
                    FolderInventoryObservation.work_id == work.id,
                    FolderInventoryObservation.path_digest == digest_path(path),
                )
            )
            kind = "directory" if stat.S_ISDIR(entry.metadata.st_mode) else "file"
            evidence = (
                entry_evidence(context, path, entry.metadata)
                if kind == "file"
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
            if (
                row is None
                or row.relative_path != path
                or row.kind != kind
                or row.evidence != evidence
            ):
                return _invalid(run, work, "changed_evidence")
    except (OSError, ValueError, StorageResolutionError):
        return _invalid(run, work, "unreadable_or_changed_evidence")
    seen = progress["seen"] + len(page.entries)
    if page.next_cookie is None:
        expected = session.scalar(
            select(func.count())
            .select_from(FolderInventoryObservation)
            .where(FolderInventoryObservation.work_id == work.id)
        )
        if seen != expected:
            return _invalid(run, work, "changed_entry_count")
        work.state = "validated_local"
        work.status = "validated"
        work.cursor = 0
        work.signature = None
        return "validated_local"
    work.cursor = page.next_cookie
    work.signature = json.dumps(
        {"seen": seen, "signature": page.signature}, separators=(",", ":")
    )
    return "pending"


def _invalid(run, work, reason):
    work.status = "refresh_required"
    run.status = "refresh_required"
    run.complete = False
    return reason
