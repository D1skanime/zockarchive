from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest
from fastapi import HTTPException, status

from endpoints.roms.version_conflict import raise_stale_version_conflict
from models.rom import Rom


def _rom(version: datetime) -> Rom:
    return cast(
        Rom,
        SimpleNamespace(id=41, incarnation_token="a" * 32, updated_at=version),
    )


def _transition(before: datetime, after: datetime) -> SimpleNamespace:
    return SimpleNamespace(
        rom_id=41,
        incarnation_token="a" * 32,
        from_updated_at=before,
        to_updated_at=after,
        origin="scan",
    )


def test_completed_scan_replacement_returns_the_one_retryable_conflict() -> None:
    before = datetime(2026, 11, 27, 10, 0, tzinfo=UTC)
    after = datetime(2026, 11, 27, 10, 1, tzinfo=UTC)
    session = Mock()
    session.execute.return_value = [(_transition(before, after), "completed")]

    with pytest.raises(HTTPException) as raised:
        raise_stale_version_conflict(session, _rom(after), before)

    assert raised.value.status_code == status.HTTP_409_CONFLICT
    assert raised.value.detail == {
        "code": "scan_replaced_version",
        "canonical_version": after.isoformat(),
    }
    session.execute.assert_called_once()


@pytest.mark.parametrize(
    ("state", "current_version"),
    [
        ("running", datetime(2026, 11, 27, 10, 1, tzinfo=UTC)),
        ("completed", datetime(2026, 11, 27, 10, 2, tzinfo=UTC)),
    ],
)
def test_unproven_or_superseded_transition_remains_a_normal_conflict(
    state: str, current_version: datetime
) -> None:
    before = datetime(2026, 11, 27, 10, 0, tzinfo=UTC)
    transition_to = datetime(2026, 11, 27, 10, 1, tzinfo=UTC)
    session = Mock()
    session.execute.return_value = [(_transition(before, transition_to), state)]

    with pytest.raises(HTTPException) as raised:
        raise_stale_version_conflict(session, _rom(current_version), before)

    assert raised.value.status_code == status.HTTP_409_CONFLICT
    assert raised.value.detail == "The metadata changed before confirmation"
