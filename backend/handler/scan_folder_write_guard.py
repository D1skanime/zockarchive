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
    entry: dict
    physical_identity: object | None
    initial_evidence: tuple | None
    initial_values: dict | None
    created_rom_ids: set[int] = field(default_factory=set)


_CURRENT: ContextVar[FolderWriteGuard | None] = ContextVar(
    "folder_scan_write_guard", default=None
)


@contextmanager
def bind_folder_write_guard(snapshot, entry, rom=None):
    from handler.scan_catalog_evidence import rom_evidence, rom_values

    guard = FolderWriteGuard(
        snapshot,
        entry["scan_relative_path"],
        entry["logical_fs_path"],
        entry["fs_name"],
        entry.get("inventory_existing_rom_id"),
        entry,
        entry.get("source_directory_identity"),
        rom_evidence(rom),
        rom_values(rom),
    )
    evidence = entry.get("_catalog_source_evidence")
    if guard.expected_rom_id is None and evidence is not None:
        guard.created_rom_ids.add(evidence[0])
    token = _CURRENT.set(guard)
    try:
        yield guard
    finally:
        _CURRENT.reset(token)


def has_folder_write_guard() -> bool:
    """Whether the current scan is bound to an inventoried folder."""
    return _CURRENT.get() is not None


def prepare_folder_write_scope(session, batch=None):
    """Lock the mapping scope before any ROMs in a guarded scan transaction."""
    guard = _CURRENT.get()
    if guard is None:
        return
    scope_key = "folder_scan_lock_scope"
    scope = (guard.snapshot.mapping_id, guard.snapshot.revision)
    previous = session.info.get(scope_key)
    if previous == scope or previous == "acquiring":
        return
    if previous is not None:
        raise ScanWriteRejected("scan_transaction_scope_conflict")
    if session.in_nested_transaction():
        raise ScanWriteRejected("scan_scope_cannot_start_in_savepoint")
    if session.new or session.dirty or session.deleted:
        raise ScanWriteRejected("scan_scope_after_pending_changes")
    connection = session.connection()
    if (
        connection.dialect.name in {"postgresql", "mysql", "mariadb"}
        and connection.get_isolation_level() != "READ COMMITTED"
    ):
        raise ScanWriteRejected("scan_scope_requires_read_committed")

    from sqlalchemy import select

    from handler.database.catalog_platform_fence import (
        lock_catalog_platforms,
        lock_catalog_storage_roots,
    )
    from models.storage import PlatformStorageMapping, StorageRoot

    session.info[scope_key] = "acquiring"
    try:
        with session.no_autoflush:
            mapping_id, revision = scope
            platform_id = session.scalar(
                select(PlatformStorageMapping.platform_id).where(
                    PlatformStorageMapping.id == mapping_id
                )
            )
            if platform_id is None or not lock_catalog_platforms(
                session, (platform_id,), shared=True
            ):
                raise ScanWriteRejected("inventory_refresh_required")
            roots = session.scalars(
                select(StorageRoot.id)
                .where(StorageRoot.active.is_(True))
                .order_by(StorageRoot.id)
                .with_for_update(read=True)
            ).all()
            lock_catalog_storage_roots(session, roots, shared=True)
            mapping = session.execute(
                select(
                    PlatformStorageMapping.platform_id, PlatformStorageMapping.version
                )
                .where(PlatformStorageMapping.id == mapping_id)
                .with_for_update()
            ).one_or_none()
            if mapping is None or mapping != (platform_id, revision):
                raise ScanWriteRejected("inventory_refresh_required")
            from handler.database.catalog_source_fence import lock_catalog_sources
            from handler.scan_catalog_evidence import (
                lock_scan_source,
                scan_source_identities,
            )

            guards = batch if batch is not None else [guard]
            prepared = [
                scan_source_identities(session, item, platform_id) for item in guards
            ]
            if batch is not None:
                lock_catalog_sources(
                    session, (key for item in prepared for key in item[0])
                )
            for item, evidence in zip(guards, prepared, strict=True):
                token = _CURRENT.set(item)
                try:
                    lock_scan_source(session, item, platform_id, evidence)
                    check_folder_write(session)
                finally:
                    _CURRENT.reset(token)
        session.info[scope_key] = scope
    except Exception:
        session.info.pop(scope_key, None)
        raise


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
