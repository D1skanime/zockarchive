"""Direct contracts for explicit metadata-unmatch learning retractions."""

from datetime import datetime, timezone
from hashlib import sha256
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import Mock

from handler.metadata.learning import mutations
from models.rom import Rom


def _rom() -> SimpleNamespace:
    return SimpleNamespace(
        id=41,
        platform_id=7,
        fs_name="Arcadia Quest II (USA) [NES].zip",
        fs_name_no_tags="Arcadia Quest II",
        updated_at=datetime(2026, 12, 11, tzinfo=timezone.utc),
    )


def test_explicit_unmatch_retracts_original_rom_context(monkeypatch) -> None:
    rom = _rom()
    repository = Mock()
    session = Mock()
    monkeypatch.setattr(mutations, "MetadataLearningRepository", lambda: repository)
    cleared = {field: None for field in mutations._METADATA_IDENTIFIER_FIELDS}

    mutations.retract_explicit_unmatch(cast(Rom, rom), cleared, session=session)

    repository.retract_context.assert_called_once_with(
        platform_id=rom.platform_id,
        rom_id=rom.id,
        source_context=rom.fs_name,
        idempotency_key=sha256(
            f"unmatch:{rom.id}:{rom.updated_at.isoformat()}".encode()
        ).hexdigest(),
        session=session,
    )


def test_partial_metadata_update_never_retracts_learning_evidence(monkeypatch) -> None:
    repository_factory = Mock()
    monkeypatch.setattr(mutations, "MetadataLearningRepository", repository_factory)
    cleared: dict[str, Any] = {
        field: None for field in mutations._METADATA_IDENTIFIER_FIELDS
    }
    cleared["launchbox_id"] = 9104

    mutations.retract_explicit_unmatch(cast(Rom, _rom()), cleared, session=Mock())

    repository_factory.assert_not_called()
