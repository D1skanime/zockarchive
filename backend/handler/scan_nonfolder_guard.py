"""Keep detached scan results tied to the catalog row they were prepared from."""

from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import wraps
from inspect import signature

from handler.database.scan_write_fence import ScanWriteRejected
from handler.scan_catalog_evidence import lock_scan_source, rom_evidence, rom_values


@dataclass
class _Guard:
    platform_id: int
    fs_path: str
    fs_name: str
    expected_rom_id: int | None
    initial_evidence: tuple | None
    initial_values: dict | None
    physical_identity: object = None
    entry: dict = field(default_factory=dict)
    created_rom_ids: set = field(default_factory=set)


_CURRENT: ContextVar[_Guard | None] = ContextVar(
    "nonfolder_catalog_guard", default=None
)


def has_nonfolder_guard():
    return _CURRENT.get() is not None


def guard_identification(func):
    """Bind evidence before asynchronous discovery can yield to another writer."""

    @wraps(func)
    async def wrapped(*args, **kwargs):
        from handler.scan_folder_write_guard import has_folder_write_guard

        if has_folder_write_guard():
            return await func(*args, **kwargs)
        bound = signature(func).bind(*args, **kwargs)
        platform, rom, fs_rom = (
            bound.arguments[k] for k in ("platform", "rom", "fs_rom")
        )
        from handler.filesystem import get_fs_rom_handler

        path = fs_rom.get("logical_fs_path") or (
            get_fs_rom_handler().get_logical_roms_fs_structure(platform.fs_slug)
        )
        guard = _Guard(
            platform.id,
            path,
            fs_rom["fs_name"],
            rom.id if rom else None,
            rom_evidence(rom),
            rom_values(rom),
            fs_rom.get("source_directory_identity"),
        )
        token = _CURRENT.set(guard)
        try:
            return await func(*args, **kwargs)
        finally:
            _CURRENT.reset(token)

    return wrapped


def prepare_nonfolder_write_scope(session):
    guard = _CURRENT.get()
    if guard is None or session.info.get("nonfolder_scan_scope"):
        return
    if (
        session.new
        or session.dirty
        or session.deleted
        or session.in_nested_transaction()
    ):
        raise ScanWriteRejected("scan_scope_after_pending_changes")
    if session.connection().get_isolation_level() != "READ COMMITTED":
        raise ScanWriteRejected("scan_scope_requires_read_committed")
    from sqlalchemy import select

    from handler.database.catalog_platform_fence import (
        lock_catalog_platforms,
        lock_catalog_storage_roots,
    )
    from models.storage import StorageRoot

    session.info["nonfolder_scan_scope"] = True
    try:
        with session.no_autoflush:
            if not lock_catalog_platforms(session, (guard.platform_id,), shared=True):
                raise ScanWriteRejected("inventory_refresh_required")
            roots = session.scalars(
                select(StorageRoot.id)
                .where(StorageRoot.active.is_(True))
                .order_by(StorageRoot.id)
                .with_for_update(read=True)
            ).all()
            lock_catalog_storage_roots(session, roots, shared=True)
            lock_scan_source(session, guard, guard.platform_id)
    except Exception:
        session.info.pop("nonfolder_scan_scope", None)
        raise
