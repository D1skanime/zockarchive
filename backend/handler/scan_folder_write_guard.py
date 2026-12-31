"""Per-game source authority checked at every enlisted scan transaction."""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from handler.database.scan_write_fence import ScanWriteRejected
from handler.scan_folder_conflicts import inspect_folder_conflicts
from handler.scan_folder_publication import (
    admitted_folder_candidate,
    revalidate_folder_publication,
)

if TYPE_CHECKING:
    from handler.scan_folder_execution import FolderScanSnapshot


@dataclass(slots=True)
class FolderWriteGuard:
    snapshot: "FolderScanSnapshot"
    path: str
    fs_path: str
    fs_name: str
    expected_rom_id: int | None
    created_rom_ids: set[int] = field(default_factory=set)


_CURRENT: ContextVar[FolderWriteGuard | None] = ContextVar(
    "folder_scan_write_guard", default=None
)


@contextmanager
def bind_folder_write_guard(snapshot, entry):
    guard = FolderWriteGuard(
        snapshot,
        entry["scan_relative_path"],
        entry["logical_fs_path"],
        entry["fs_name"],
        entry.get("inventory_existing_rom_id"),
    )
    token = _CURRENT.set(guard)
    try:
        yield
    finally:
        _CURRENT.reset(token)


def check_folder_write(session):
    guard = _CURRENT.get()
    if guard is None:
        return
    snapshot = guard.snapshot
    args = (
        snapshot.mapping_id,
        snapshot.revision,
        snapshot.actor_id,
        snapshot.run_id,
        snapshot.generation,
        guard.path,
    )
    try:
        with session.no_autoflush:
            candidate = admitted_folder_candidate(*args, session=session)
            revalidate_folder_publication(*args, session=session)
            groups = None
            if candidate.kind == "grouped":
                from handler.scan_folder_classification import _descriptor_group
                from handler.storage.read_context import MappingReadContext

                members = {
                    str(PurePosixPath(guard.path).parent / name)
                    for name in candidate.grouped_source_files
                }
                if (
                    _descriptor_group(
                        MappingReadContext(
                            snapshot.mapping_id, snapshot.revision, session=session
                        ),
                        guard.path,
                    )
                    != members
                ):
                    raise ValueError("inventory_refresh_required")
                groups = {guard.path: members}
            result = inspect_folder_conflicts(
                snapshot.mapping_id,
                snapshot.revision,
                [guard.path],
                groups=groups,
                session=session,
            )[0]
    except (ValueError, OSError):
        raise ScanWriteRejected("inventory_refresh_required") from None
    allowed = guard.created_rom_ids | (
        {guard.expected_rom_id} if guard.expected_rom_id else set()
    )
    if (
        result.state == "conflict"
        or (result.state == "exact" and result.rom_id not in allowed)
        or (result.state == "new" and guard.expected_rom_id is not None)
    ):
        raise ScanWriteRejected("inventory_conflict_unresolved")


def remember_pending_roms(session):
    guard = _CURRENT.get()
    if guard is None:
        return
    from models.rom import Rom

    pending = [
        rom
        for rom in session.new
        if isinstance(rom, Rom)
        and (rom.fs_path, rom.fs_name) == (guard.fs_path, guard.fs_name)
    ]
    if pending:
        session.info["folder_scan_pending_roms"] = (guard, pending)


def remember_inserted_roms(session, _flush_context):
    pending = session.info.pop("folder_scan_pending_roms", None)
    if pending:
        guard, roms = pending
        guard.created_rom_ids.update(rom.id for rom in roms if rom.id is not None)
