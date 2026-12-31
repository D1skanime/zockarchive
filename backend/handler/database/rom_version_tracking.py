"""Track scan-owned ROM version replacements alongside database mutations."""

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from handler.database.scan_write_fence import current_scan_operation_id
from models.rom import Rom
from models.rom_version_transition import RomVersionTransition
from utils.rom_source_key import rom_source_key


def locked_rom_version(
    session: Session, rom_id: int | None
) -> tuple[str, datetime] | None:
    """Read the durable identity and version before a detached ROM merge."""
    if rom_id is None:
        return None
    return session.execute(
        select(Rom.incarnation_token, Rom.updated_at)
        .where(Rom.id == rom_id)
        .with_for_update()
    ).one_or_none()


def merge_rom_with_scan_version_tracking(session: Session, rom: Rom) -> Rom:
    """Merge a ROM and append its scan transition in the same transaction."""
    previous = locked_rom_version(session, rom.id)
    merged = session.merge(rom)
    session.flush()
    record_scan_version_transition(session, merged, previous)
    return merged


def update_rom_with_scan_version_tracking(
    session: Session, id: int, data: dict, current: Rom | None
) -> Rom | None:
    """Apply the existing bulk update and record a scan-owned version advance."""
    previous = (
        (current.incarnation_token, current.updated_at) if current is not None else None
    )
    if "fs_source_key" in data:
        raise ValueError("rom_source_key_is_derived")
    if "fs_name" in data or "fs_path" in data:
        if current is None:
            raise ValueError("rom_source_identity_missing")
        data = {
            **data,
            "fs_source_key": rom_source_key(
                data.get("fs_path", current.fs_path),
                data.get("fs_name", current.fs_name),
            ),
        }
    session.execute(
        update(Rom)
        .where(Rom.id == id)
        .values(**data)
        .execution_options(synchronize_session="evaluate")
    )
    session.flush()
    updated = session.scalar(
        select(Rom).where(Rom.id == id).execution_options(populate_existing=True)
    )
    if updated is not None:
        record_scan_version_transition(session, updated, previous)
    return updated


def record_scan_version_transition(
    session: Session,
    rom: Rom,
    previous: tuple[str, datetime] | None,
) -> None:
    """Append evidence only when the current scan advanced the same ROM instance."""
    operation_id = current_scan_operation_id()
    if (
        previous is None
        or previous[0] != rom.incarnation_token
        or operation_id is None
        or _same_timestamp(previous[1], rom.updated_at)
    ):
        return
    session.add(
        RomVersionTransition(
            rom_id=rom.id,
            incarnation_token=rom.incarnation_token,
            from_updated_at=previous[1],
            to_updated_at=rom.updated_at,
            origin="scan",
            scan_operation_id=operation_id,
        )
    )


def _same_timestamp(left: datetime, right: datetime) -> bool:
    """Compare driver timestamps using their UTC instant."""
    return _as_utc(left) == _as_utc(right)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
