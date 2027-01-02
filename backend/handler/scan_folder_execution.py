"""Bind a completed private inventory to one durable mapped scan."""

import stat
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import PurePosixPath

from sqlalchemy import select

from decorators.database import begin_session, scan_shared_writer
from handler.filesystem.storage_policy import StorageOperation
from handler.scan_folder_inventory import (
    begin_folder_inventory,
    continue_folder_inventory,
)
from handler.scan_folder_publication import validate_folder_snapshot
from handler.scan_operation_checkpoint import SourceEvidenceRejected
from handler.storage.read_context import MappingReadContext
from models.scan_folder_inventory import FolderInventoryRun
from models.scan_operation import ScanOperation


@dataclass(frozen=True, slots=True)
class FolderScanSnapshot:
    mapping_id: int
    revision: int
    actor_id: int
    run_id: str
    generation: int
    scope: str
    reuse_allowed: bool
    selected_file: str | None = None


_CURRENT: ContextVar[FolderScanSnapshot | None] = ContextVar(
    "scan_folder_snapshot", default=None
)
_ENTRIES: ContextVar[list[dict] | None] = ContextVar(
    "scan_folder_entries", default=None
)
_REVISIT: ContextVar[bool] = ContextVar("scan_folder_revisit", default=False)


@contextmanager
def bind_folder_snapshot(snapshot, entries, *, revisit=False):
    token = _CURRENT.set(snapshot)
    entries_token = _ENTRIES.set(entries)
    revisit_token = _REVISIT.set(revisit)
    try:
        yield
    finally:
        _REVISIT.reset(revisit_token)
        _ENTRIES.reset(entries_token)
        _CURRENT.reset(token)


def current_folder_snapshot():
    return _CURRENT.get()


def current_folder_entries():
    return _ENTRIES.get()


def current_folder_revisit():
    return _REVISIT.get()


@begin_session
@scan_shared_writer
def _last_completed_reference(actor_id, mapping_id, *, session=None):
    records = session.execute(
        select(ScanOperation.checkpoint, ScanOperation.command)
        .where(
            ScanOperation.actor_id == actor_id,
            ScanOperation.state == "completed",
        )
        .order_by(ScanOperation.created_at.desc())
        .limit(32)
    )
    for checkpoint, command in records:
        request = (command or {}).get("request", {})
        if request.get("type") != "quick" or any(
            request.get(key)
            for key in (
                "roms_ids",
                "metadata_only",
                "media_only",
                "filesystem_scope_paths",
            )
        ):
            continue
        reference = (
            (checkpoint or {}).get("folder_inventories", {}).get(str(mapping_id))
        )
        if isinstance(reference, dict) and set(reference) == {"run_id", "generation"}:
            return reference
    return None


@begin_session
@scan_shared_writer
def _is_completed_baseline(actor_id, run_id, reference, *, session=None):
    if reference is None:
        return False
    run = session.get(FolderInventoryRun, run_id)
    return bool(
        run is not None
        and run.actor_id == actor_id
        and (run.baseline_run_id, run.baseline_generation)
        == (reference["run_id"], reference["generation"])
    )


def inventory_scope_for_command(command):
    """Bind a selected file to its containing inventory and its exact path."""
    scope = dict(command.options).get("relative_path", "")
    selected_file = None
    if scope:
        context = MappingReadContext(command.mapping_id, command.expected_revision)
        with context.open(StorageOperation.STAT, scope) as source:
            mode = source.stat().st_mode
        context.boundary()
        if stat.S_ISREG(mode):
            selected_file = scope
            scope = str(PurePosixPath(scope).parent)
            if scope == ".":
                scope = ""
    return scope, selected_file


def prepare_folder_snapshot(command, actor_id, policy, repository, write_context):
    """Checkpoint bounded inventory continuations before scan side effects."""
    scope, selected_file = inventory_scope_for_command(command)
    supplied = policy.get("folder_inventory_snapshots", {}).get(str(command.mapping_id))
    execution = repository.execution(write_context.operation_id)
    checkpoint = execution["checkpoint"]
    stored = checkpoint.get("folder_inventories", {}).get(str(command.mapping_id))
    if supplied:
        reference = supplied
        if stored and stored != supplied:
            raise SourceEvidenceRejected("inventory_refresh_required")
    elif stored:
        reference = stored
    else:
        baseline = _last_completed_reference(actor_id, command.mapping_id)
        try:
            run = begin_folder_inventory(
                command.mapping_id,
                command.expected_revision,
                actor_id,
                scope,
                baseline_id=baseline["run_id"] if baseline else None,
                baseline_generation=baseline["generation"] if baseline else None,
            )
        except ValueError:
            if baseline is None:
                raise
            run = begin_folder_inventory(
                command.mapping_id, command.expected_revision, actor_id, scope
            )
        reference = {"run_id": run.run_id, "generation": run.generation}
        _save_reference(repository, write_context, command.mapping_id, reference)
    if not supplied:
        refreshes = 0
        while True:
            try:
                page = validate_folder_snapshot(
                    command.mapping_id,
                    command.expected_revision,
                    actor_id,
                    reference["run_id"],
                    reference["generation"],
                    scope,
                )
            except ValueError:
                page = None
            if page is not None:
                break
            try:
                run = continue_folder_inventory(
                    command.mapping_id,
                    command.expected_revision,
                    actor_id,
                    reference["run_id"],
                    reference["generation"],
                )
            except ValueError:
                if not checkpoint.get("folder_scan_started", False) and refreshes == 0:
                    run = begin_folder_inventory(
                        command.mapping_id, command.expected_revision, actor_id, scope
                    )
                    refreshes += 1
                else:
                    raise SourceEvidenceRejected("inventory_refresh_required") from None
            reference = {"run_id": run.run_id, "generation": run.generation}
            _save_reference(repository, write_context, command.mapping_id, reference)
            if (
                not run.complete
                and run.status == "refresh_required"
                and not checkpoint.get("folder_scan_started", False)
                and refreshes == 0
            ):
                run = begin_folder_inventory(
                    command.mapping_id, command.expected_revision, actor_id, scope
                )
                refreshes += 1
                reference = {"run_id": run.run_id, "generation": run.generation}
                _save_reference(
                    repository, write_context, command.mapping_id, reference
                )
                continue
            if not run.complete and run.status not in {
                "pending",
                "revalidating",
                "validated_local",
                "pending_finalization",
            }:
                raise SourceEvidenceRejected("inventory_review_required")
    try:
        validate_folder_snapshot(
            command.mapping_id,
            command.expected_revision,
            actor_id,
            reference["run_id"],
            reference["generation"],
            scope,
        )
        if selected_file:
            from handler.scan_folder_publication import admitted_folder_selection

            selected = admitted_folder_selection(
                command.mapping_id,
                command.expected_revision,
                actor_id,
                reference["run_id"],
                reference["generation"],
                selected_file,
            )
            selected_file = selected.relative_path
    except ValueError:
        raise SourceEvidenceRejected("inventory_refresh_required") from None
    _save_reference(repository, write_context, command.mapping_id, reference)
    baseline = _last_completed_reference(actor_id, command.mapping_id)
    return FolderScanSnapshot(
        command.mapping_id,
        command.expected_revision,
        actor_id,
        reference["run_id"],
        reference["generation"],
        scope,
        _is_completed_baseline(actor_id, reference["run_id"], baseline),
        selected_file,
    )


def _save_reference(repository, context, mapping_id, reference):
    checkpoint = repository.execution(context.operation_id)["checkpoint"]
    references = dict(checkpoint.get("folder_inventories", {}))
    references[str(mapping_id)] = reference
    repository.worker_update(
        context,
        checkpoint=checkpoint
        | {
            "folder_inventories": references,
            "folder_scan_started": checkpoint.get("folder_scan_started", False),
        },
    )


def mark_folder_scan_started(repository, context):
    checkpoint = repository.execution(context.operation_id)["checkpoint"]
    if not checkpoint.get("folder_scan_started", False):
        repository.worker_update(
            context,
            checkpoint=checkpoint
            | {
                "folder_scan_started": True,
                "folder_batch_cursors": checkpoint.get("folder_batch_cursors", {}),
                "folder_batch_stats": checkpoint.get("folder_batch_stats", {}),
            },
        )


def folder_batch_cursor(repository, context, mapping_id):
    checkpoint = repository.execution(context.operation_id)["checkpoint"]
    value = checkpoint.get("folder_batch_cursors", {}).get(str(mapping_id), [0, 0])
    if value is None:
        return None
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(type(v) is not int or v < 0 for v in value)
    ):
        raise SourceEvidenceRejected("inventory_refresh_required")
    return tuple(value)


def save_folder_batch_cursor(repository, context, mapping_id, cursor, stats):
    checkpoint = repository.execution(context.operation_id)["checkpoint"]
    cursors = dict(checkpoint.get("folder_batch_cursors", {}))
    cursors[str(mapping_id)] = list(cursor) if cursor is not None else None
    repository.worker_update(
        context,
        checkpoint=checkpoint
        | {"folder_batch_cursors": cursors, "folder_batch_stats": stats},
    )
