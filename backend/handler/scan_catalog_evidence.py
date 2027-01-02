"""Transaction-scoped source evidence for an inventoried scan candidate."""

from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import event, select

from handler.database.catalog_source_fence import (
    lock_catalog_sources,
    logical_source_identity,
    physical_source_identity,
)
from handler.database.scan_write_fence import ScanWriteRejected
from models.rom import Rom, RomSourceDirectoryIdentity
from utils.rom_source_key import rom_source_key

_RELATED = ContextVar("scan_related_catalog_sources", default=())


@contextmanager
def related_scan_sources(rom_ids):
    token = _RELATED.set(tuple(rom_ids))
    try:
        yield
    finally:
        _RELATED.reset(token)


def _related(session):
    result = []
    for rom_id in sorted(set(_RELATED.get())):
        row = session.execute(
            select(
                Rom.id, Rom.platform_id, Rom.fs_source_key, Rom.incarnation_token
            ).where(Rom.id == rom_id)
        ).one_or_none()
        if row is not None:
            result.append((tuple(row), _physical(session, rom_id)))
    return result


def rom_evidence(rom):
    if rom is None:
        return None
    return (
        rom.id,
        rom.incarnation_token,
        rom.updated_at,
        rom.platform_id,
        rom.fs_path,
        rom.fs_name,
    )


def _current(session, platform_id, key):
    return session.execute(
        select(
            Rom.id,
            Rom.incarnation_token,
            Rom.updated_at,
            Rom.platform_id,
            Rom.fs_path,
            Rom.fs_name,
        ).where(Rom.platform_id == platform_id, Rom.fs_source_key == key)
    ).one_or_none()


def _physical(session, rom_id):
    if rom_id is None:
        return None
    return session.execute(
        select(
            RomSourceDirectoryIdentity.storage_root_id,
            RomSourceDirectoryIdentity.device,
            RomSourceDirectoryIdentity.inode,
        ).where(RomSourceDirectoryIdentity.rom_id == rom_id)
    ).one_or_none()


def lock_scan_source(session, guard, platform_id):
    """Lock source identities and reject evidence prepared before a change."""
    key = rom_source_key(guard.fs_path, guard.fs_name)
    identities = [logical_source_identity(platform_id, key)]
    physical = guard.physical_identity
    if physical is not None:
        if not isinstance(physical, dict):
            raise ScanWriteRejected("inventory_refresh_required")
        try:
            identities.append(
                physical_source_identity(
                    physical["storage_root_id"], physical["device"], physical["inode"]
                )
            )
        except (KeyError, TypeError, ValueError):
            raise ScanWriteRejected("inventory_refresh_required") from None
    candidate = _current(session, platform_id, key)
    stored = _physical(session, candidate.id if candidate else None)
    if stored is not None:
        identities.append(physical_source_identity(*stored))
    related = _related(session)
    for row, source in related:
        identities.append(logical_source_identity(row[1], row[2]))
        if source is not None:
            identities.append(physical_source_identity(*source))
    lock_catalog_sources(session, identities)
    current = _current(session, platform_id, key)
    expected = guard.entry.get("_catalog_source_evidence", guard.initial_evidence)
    expected_physical = guard.entry.get("_catalog_physical_evidence", stored)
    if (
        candidate != current
        or related != _related(session)
        or stored != _physical(session, current.id if current else None)
        or stored != expected_physical
        or (expected is not None and tuple(current or ()) != expected)
    ):
        raise ScanWriteRejected("inventory_conflict_unresolved")
    if expected is None and guard.expected_rom_id is not None:
        if current is None or current.id != guard.expected_rom_id:
            raise ScanWriteRejected("inventory_conflict_unresolved")
    if expected is None and guard.expected_rom_id is None and current is not None:
        if current.id not in guard.created_rom_ids:
            raise ScanWriteRejected("inventory_conflict_unresolved")
    session.info["scan_source_capture"] = (guard, platform_id, key)
    if not session.info.get("scan_source_capture_listener"):
        event.listen(session, "before_commit", _capture)
        event.listen(session, "after_flush_postexec", _capture_after_flush)
        event.listen(session, "after_commit", _commit_capture)
        event.listen(session, "after_transaction_end", _end_capture)
        session.info["scan_source_capture_listener"] = True


def _capture(session):
    scope = session.info.get("scan_source_capture")
    if scope is not None:
        guard, platform_id, key = scope
        current = _current(session, platform_id, key)
        physical = _physical(session, current.id if current else None)
        session.info["scan_source_next"] = (
            guard,
            tuple(current) if current else None,
            tuple(physical) if physical else None,
        )


def _capture_after_flush(session, _context):
    _capture(session)


def _commit_capture(session):
    pending = session.info.get("scan_source_next")
    if pending is not None:
        guard, evidence, physical = pending
        guard.entry["_catalog_source_evidence"] = evidence
        guard.entry["_catalog_physical_evidence"] = physical
        if evidence is not None:
            guard.created_rom_ids.add(evidence[0])


def _end_capture(session, transaction):
    if transaction.parent is None:
        session.info.pop("scan_source_capture", None)
        session.info.pop("scan_source_next", None)
