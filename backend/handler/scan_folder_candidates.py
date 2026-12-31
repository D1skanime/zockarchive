"""Translate a complete folder snapshot into mapping-relative scan entries."""

import hashlib
from pathlib import PurePosixPath

from handler.filesystem.roms_handler import FSRomsHandler
from handler.scan_folder_candidate_selection import candidate_matches_selection
from handler.scan_folder_conflicts import inspect_folder_conflicts
from handler.scan_folder_inventory_results import (
    FolderCandidate,
    get_folder_candidate_page,
)
from handler.scan_operation_checkpoint import SourceEvidenceRejected
from handler.storage.read_context import MappingReadContext

MAX_SCAN_CANDIDATES = 2048


def scope_media_roms(mapping, selected, entries, roms):
    """Keep media work inside admitted source identities and the selected scope."""
    by_identity = {
        (entry["logical_fs_path"], entry["fs_name"]): entry for entry in entries
    }
    scoped = []
    for rom in roms:
        try:
            relative = (
                (PurePosixPath(rom.fs_path) / rom.fs_name)
                .relative_to(PurePosixPath(mapping.relative_path))
                .as_posix()
            )
        except ValueError:
            continue
        if (
            selected
            and relative != selected
            and not relative.startswith(selected + "/")
        ):
            continue
        if (rom.fs_path, rom.fs_name) in by_identity:
            scoped.append(rom)
    return scoped, by_identity


def snapshot_entries(snapshot, *, cursor=None):
    """Return candidates, or one bounded page and its cursor when requested."""
    context = MappingReadContext(snapshot.mapping_id, snapshot.revision)
    mapping = context.validate()
    candidates: list[FolderCandidate] = []
    paged = cursor is not None
    cursor = tuple(cursor) if paged else (0, 0)
    while True:
        page = get_folder_candidate_page(
            snapshot.mapping_id,
            snapshot.revision,
            snapshot.actor_id,
            snapshot.run_id,
            snapshot.generation,
            work_cursor=cursor[0],
            observation_cursor=cursor[1],
        )
        if not page.complete or page.scope != snapshot.scope:
            raise SourceEvidenceRejected("inventory_refresh_required")
        candidates.extend(
            candidate
            for candidate in page.candidates
            if candidate_matches_selection(candidate, snapshot.selected_file)
        )
        if len(candidates) > MAX_SCAN_CANDIDATES:
            raise SourceEvidenceRejected("inventory_selection_too_large")
        if any(
            candidate.kind not in {"flat", "nested", "grouped"}
            for candidate in candidates
        ):
            raise SourceEvidenceRejected("inventory_group_unsupported")
        if page.continuation is not None and page.continuation <= cursor:
            raise SourceEvidenceRejected("inventory_refresh_required")
        if paged and (candidates or page.continuation is None):
            break
        if page.continuation is None:
            break
        cursor = page.continuation
    if snapshot.selected_file and not candidates and page.continuation is None:
        raise SourceEvidenceRejected("inventory_candidate_unobserved")
    entries = []
    ordered = sorted(candidate.relative_path for candidate in candidates)
    if any(b.startswith(a + "/") for a, b in zip(ordered, ordered[1:], strict=False)):
        raise SourceEvidenceRejected("inventory_conflict_unresolved")
    for offset in range(0, len(candidates), 256):
        group = candidates[offset : offset + 256]
        try:
            statuses = inspect_folder_conflicts(
                snapshot.mapping_id,
                snapshot.revision,
                [candidate.relative_path for candidate in group],
                groups={
                    candidate.relative_path: [
                        str(PurePosixPath(candidate.relative_path).parent / name)
                        for name in candidate.grouped_source_files
                    ]
                    for candidate in group
                    if candidate.kind == "grouped"
                },
            )
        except ValueError:
            raise SourceEvidenceRejected("inventory_conflict_unresolved") from None
        conflicts = [item for item in statuses if item.state == "conflict"]
        if conflicts:
            _record_conflicts(snapshot, conflicts)
            raise SourceEvidenceRejected("inventory_historical_conflict")
        for candidate, status in zip(group, statuses, strict=True):
            path = PurePosixPath(candidate.relative_path)
            parent = str(path.parent)
            if parent == ".":
                parent = ""
            entry = {
                "fs_name": path.name,
                "flat": candidate.kind in {"flat", "grouped"},
                "nested": candidate.kind == "nested",
                "scan_relative_path": candidate.relative_path,
                "logical_fs_path": "/".join(
                    part for part in (mapping.relative_path, parent) if part
                ),
                "files": [],
                "crc_hash": "",
                "md5_hash": "",
                "sha1_hash": "",
                "ra_hash": "",
                "inventory_existing_rom_id": status.rom_id,
                "inventory_unchanged": snapshot.reuse_allowed and candidate.unchanged,
            }
            if candidate.kind == "grouped":
                entry["grouped_source_files"] = list(candidate.grouped_source_files)
            if candidate.kind == "nested":
                handler = FSRomsHandler.for_mapping(mapping, candidate.relative_path)
                identity = handler.source_directory_identity(path.name)
                if identity is None:
                    raise SourceEvidenceRejected("inventory_refresh_required")
                entry["source_directory_identity"] = identity
            entries.append(entry)
    from handler.scan_folder_resume import mark_missing_folder_files

    mark_missing_folder_files(entries)
    context.boundary()
    next_cursor = None if snapshot.selected_file and entries else page.continuation
    return (entries, next_cursor) if paged else entries


def snapshot_entry_for_path(snapshot, path):
    """Find an admitted path without retaining prior pages in memory."""
    cursor = (0, 0)
    while cursor is not None:
        entries, cursor = snapshot_entries(snapshot, cursor=cursor)
        for entry in entries:
            if entry["scan_relative_path"] == path:
                return entry
    raise SourceEvidenceRejected("inventory_candidate_unobserved")


def _record_conflicts(snapshot, conflicts):
    """Publish bounded mapping-relative conflict paths under the scan fence."""
    from handler.database.scan_operations_handler import DBScanOperationsHandler
    from handler.database.scan_write_fence import current_scan_write_context

    context = current_scan_write_context()
    if context is None:
        return
    from handler.scan_operation_checkpoint import current_checkpoint_command

    command = current_checkpoint_command()
    scope = dict(command.options).get("relative_path", "") if command else ""
    paths = {
        path if not scope or path == scope or path.startswith(scope + "/") else scope
        for path in (conflict.relative_path for conflict in conflicts)
    }
    for path in sorted(paths)[:32]:
        DBScanOperationsHandler().record_worker_item(
            context,
            {
                "target_key": "conflict-" + hashlib.sha256(path.encode()).hexdigest(),
                "mapping_id": snapshot.mapping_id,
                "expected_revision": snapshot.revision,
                "relative_path": path,
                "provider": "",
                "outcome": "warning",
                "cause_code": "inventory_historical_conflict",
            },
        )
