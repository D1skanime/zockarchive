"""Durable scan provenance for one bounded optimistic-concurrency recovery."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import TIMESTAMP, ForeignKey, Index, String, select
from sqlalchemy.dialects.mysql import TIMESTAMP as MYSQL_TIMESTAMP
from sqlalchemy.orm import Mapped, Session, mapped_column

from models.base import BaseModel
from models.rom import INCARNATION_TOKEN_LENGTH, Rom
from models.scan_operation import ScanOperation

_PRECISE_TIMESTAMP = TIMESTAMP(timezone=True).with_variant(
    MYSQL_TIMESTAMP(fsp=6), "mysql", "mariadb"
)
_COMPLETED_SCAN_STATES = frozenset({"completed", "completed-with-warnings"})


class RomVersionTransition(BaseModel):
    """Record the one scan operation that replaced a ROM version.

    Rows are append-only evidence. They deliberately contain no metadata
    payload, so a stale edit can learn only the canonical version to refresh.
    """

    __tablename__ = "rom_version_transitions"
    __table_args__ = (
        Index(
            "ix_rom_version_transition_lookup",
            "rom_id",
            "incarnation_token",
            "from_updated_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    incarnation_token: Mapped[str] = mapped_column(String(INCARNATION_TOKEN_LENGTH))
    from_updated_at: Mapped[datetime] = mapped_column(_PRECISE_TIMESTAMP)
    to_updated_at: Mapped[datetime] = mapped_column(_PRECISE_TIMESTAMP)
    origin: Mapped[str] = mapped_column(String(16), default="scan")
    scan_operation_id: Mapped[str] = mapped_column(
        ForeignKey("scan_operations.id", ondelete="CASCADE")
    )


def record_scan_version_transition(
    session: Session, rom: Rom, from_updated_at: datetime | None
) -> None:
    """Append evidence only for a scan write that actually advanced a ROM."""
    from handler.database.scan_write_fence import current_scan_operation_id

    operation_id = current_scan_operation_id()
    if (
        operation_id is None
        or from_updated_at is None
        or _same_timestamp(from_updated_at, rom.updated_at)
    ):
        return
    session.add(
        RomVersionTransition(
            rom_id=rom.id,
            incarnation_token=rom.incarnation_token,
            from_updated_at=from_updated_at,
            to_updated_at=rom.updated_at,
            origin="scan",
            scan_operation_id=operation_id,
        )
    )


def scan_replaced_version(
    session: Session, rom: Rom, expected_version: datetime
) -> datetime | None:
    """Return a canonical version only for one completed scan replacement."""
    transitions = list(
        session.execute(
            select(RomVersionTransition, ScanOperation.state)
            .join(
                ScanOperation,
                ScanOperation.id == RomVersionTransition.scan_operation_id,
            )
            .where(
                RomVersionTransition.rom_id == rom.id,
                RomVersionTransition.incarnation_token == rom.incarnation_token,
                RomVersionTransition.origin == "scan",
            )
        )
    )
    matching = [
        (transition, state)
        for transition, state in transitions
        if _same_timestamp(transition.from_updated_at, expected_version)
    ]
    if len(matching) != 1:
        return None
    transition, state = matching[0]
    if (
        not _same_timestamp(transition.to_updated_at, rom.updated_at)
        or state not in _COMPLETED_SCAN_STATES
    ):
        return None
    return transition.to_updated_at


def _same_timestamp(left: datetime, right: datetime) -> bool:
    """Compare database timestamps independent of driver timezone materialization."""
    return _as_utc(left) == _as_utc(right)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
