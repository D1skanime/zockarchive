"""Bound a stale ROM write recovery to its completed scan replacement."""

from datetime import datetime, timezone
from typing import NoReturn

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from endpoints.responses.rom_version_conflict import RomVersionConflictDetail
from models.rom import Rom
from models.rom_version_transition import RomVersionTransition
from models.scan_operation import ScanOperation

_COMPLETED_SCAN_STATES = frozenset({"completed", "completed-with-warnings"})

ROM_VERSION_CONFLICT_RESPONSE: dict[int, dict[str, object]] = {
    status.HTTP_409_CONFLICT: {
        "model": RomVersionConflictDetail,
        "description": "A completed scan replaced the submitted ROM version.",
    }
}


def raise_stale_version_conflict(
    session: Session, rom: Rom, expected_version: datetime
) -> NoReturn:
    """Raise the only recoverable stale-write conflict, or the ordinary conflict."""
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
    if len(matching) == 1:
        transition, state = matching[0]
        if (
            _same_timestamp(transition.to_updated_at, rom.updated_at)
            and state in _COMPLETED_SCAN_STATES
        ):
            detail = RomVersionConflictDetail(
                code="scan_replaced_version",
                canonical_version=transition.to_updated_at,
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=detail.model_dump(mode="json"),
            )

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="The metadata changed before confirmation",
    )


def _same_timestamp(left: datetime, right: datetime) -> bool:
    """Compare driver timestamps using their UTC instant."""
    return _as_utc(left) == _as_utc(right)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
