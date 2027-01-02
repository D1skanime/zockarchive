"""Transaction-scoped source evidence for an inventoried scan candidate."""

from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from typing import Any

from sqlalchemy import event, inspect, select
from sqlalchemy.orm.attributes import NO_VALUE

from handler.database.catalog_source_fence import (
    lock_catalog_sources,
    logical_source_identity,
    physical_source_identity,
)
from handler.database.scan_write_fence import ScanWriteRejected
from models.rom import Rom, RomSourceDirectoryIdentity
from utils.rom_source_key import rom_source_key

_RELATED: ContextVar[tuple[int, ...]] = ContextVar(
    "scan_related_catalog_sources", default=()
)
_RELATED_VALUES: ContextVar[dict[int, dict[str, Any]] | None] = ContextVar(
    "scan_related_catalog_values", default=None
)


@contextmanager
def related_scan_sources(rom_ids, *, expected_values=None):
    token = _RELATED.set(tuple(rom_ids))
    values_token = _RELATED_VALUES.set(expected_values or {})
    try:
        yield
    finally:
        _RELATED_VALUES.reset(values_token)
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


def rom_values(rom):
    """Capture loaded column values without relying on timestamp precision."""
    if rom is None:
        return None
    state = inspect(rom)
    return {
        column.key: deepcopy(state.attrs[column.key].loaded_value)
        for column in Rom.__table__.columns
        if state.attrs[column.key].loaded_value is not NO_VALUE
    }


def _values(session, rom_id):
    if rom_id is None:
        return None
    row = (
        session.execute(select(Rom.__table__).where(Rom.id == rom_id))
        .mappings()
        .one_or_none()
    )
    return deepcopy(dict(row)) if row is not None else None


def _same_values(expected, current):
    return expected is None or (
        current is not None
        and all(current.get(key) == value for key, value in expected.items())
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


def scan_source_identities(session, guard, platform_id):
    """Collect all identities before a batch acquires any source locks."""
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
    return identities, candidate, stored, related


def lock_scan_source(session, guard, platform_id, prepared=None):
    """Lock source identities and reject evidence prepared before a change."""
    key = rom_source_key(guard.fs_path, guard.fs_name)
    identities, candidate, stored, related = prepared or scan_source_identities(
        session, guard, platform_id
    )
    lock_catalog_sources(session, identities)
    current = _current(session, platform_id, key)
    expected = guard.entry.get("_catalog_source_evidence", guard.initial_evidence)
    expected_values = guard.entry.get("_catalog_source_values", guard.initial_values)
    expected_physical = guard.entry.get("_catalog_physical_evidence", stored)
    if (
        candidate != current
        or related != _related(session)
        or any(
            not _same_values(values, _values(session, rom_id))
            for rom_id, values in (_RELATED_VALUES.get() or {}).items()
        )
        or stored != _physical(session, current.id if current else None)
        or stored != expected_physical
        or (expected is not None and tuple(current or ()) != expected)
        or not _same_values(
            expected_values, _values(session, current.id if current else None)
        )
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
        values = _values(session, current.id if current else None)
        session.info["scan_source_next"] = (
            guard,
            tuple(current) if current else None,
            tuple(physical) if physical else None,
            values,
        )


def _capture_after_flush(session, _context):
    _capture(session)


def _commit_capture(session):
    pending = session.info.get("scan_source_next")
    if pending is not None:
        guard, evidence, physical, values = pending
        guard.entry["_catalog_source_evidence"] = evidence
        guard.entry["_catalog_physical_evidence"] = physical
        guard.entry["_catalog_source_values"] = values
        if evidence is not None:
            guard.created_rom_ids.add(evidence[0])


def _end_capture(session, transaction):
    if transaction.parent is None:
        session.info.pop("scan_source_capture", None)
        session.info.pop("scan_source_next", None)
