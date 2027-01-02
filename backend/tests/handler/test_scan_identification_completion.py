"""Direct contracts for post-identification completion fencing."""

from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest

from handler.scan_identification_completion import (
    bind_identification_completion,
    protect_identification_completion,
    record_identification_completion,
)
from models.rom import Rom


def make_child(rom_id: int) -> Rom:
    return cast(Rom, SimpleNamespace(id=rom_id))


@pytest.mark.asyncio
async def test_normal_completion_records_bound_child_once(monkeypatch):
    child = make_child(41)
    recorded: list[Rom] = []
    monkeypatch.setattr(
        "handler.scan_operation_checkpoint.record_completed_game", recorded.append
    )

    @protect_identification_completion
    async def identify():
        bind_identification_completion(child)
        return "finished"

    assert await identify() == "finished"
    assert recorded == [child]


@pytest.mark.asyncio
async def test_explicit_completion_is_not_recorded_again(monkeypatch):
    child = make_child(42)
    recorded: list[Rom] = []
    monkeypatch.setattr(
        "handler.scan_operation_checkpoint.record_completed_game", recorded.append
    )

    @protect_identification_completion
    async def identify():
        bind_identification_completion(child)
        record_identification_completion(child)

    await identify()
    assert recorded == [child]


@pytest.mark.asyncio
async def test_post_scan_error_still_records_bound_child(monkeypatch):
    child = make_child(43)
    recorded: list[Rom] = []
    monkeypatch.setattr(
        "handler.scan_operation_checkpoint.record_completed_game", recorded.append
    )

    @protect_identification_completion
    async def identify():
        bind_identification_completion(child)
        raise RuntimeError("provider-media-failed")

    with pytest.raises(RuntimeError, match="provider-media-failed"):
        await identify()
    assert recorded == [child]


@pytest.mark.asyncio
async def test_checkpoint_failure_does_not_replace_post_scan_error(monkeypatch):
    child = make_child(44)

    def checkpoint_failure(_rom):
        raise ValueError("checkpoint-write-failed")

    monkeypatch.setattr(
        "handler.scan_operation_checkpoint.record_completed_game", checkpoint_failure
    )

    @protect_identification_completion
    async def identify():
        bind_identification_completion(child)
        raise RuntimeError("provider-media-failed")

    with pytest.raises(RuntimeError, match="provider-media-failed"):
        await identify()


@pytest.mark.asyncio
async def test_checkpoint_failure_without_scan_error_remains_visible(monkeypatch):
    child = make_child(45)

    def checkpoint_failure(_rom):
        raise ValueError("checkpoint-write-failed")

    monkeypatch.setattr(
        "handler.scan_operation_checkpoint.record_completed_game", checkpoint_failure
    )

    @protect_identification_completion
    async def identify():
        bind_identification_completion(child)

    with pytest.raises(ValueError, match="checkpoint-write-failed"):
        await identify()


@pytest.mark.asyncio
async def test_review_facts_survive_merge_and_media_reload_to_checkpoint(monkeypatch):
    from handler import (
        scan_collection_finalize,
        scan_metadata_result,
        scan_operation_checkpoint,
    )
    from handler.database import scan_operations_handler, scan_write_fence

    original = make_child(9)
    decision = SimpleNamespace(
        level=SimpleNamespace(value="open"),
        model_version="local-profile-v4",
        catalog_versions=[],
        index_version=1,
        origin="ordinary",
        reasons=["no_compatible_candidate"],
        bounded_candidate_count=0,
        ranked_candidates=[],
        target=None,
        rank_separation=None,
        exact_targets=[],
        reason_code="no_compatible_candidate",
    )
    scan_metadata_result.record_scan_decision_attribution(original, decision)
    merged = make_child(9)
    scan_metadata_result.transfer_scan_decision_attribution(original, merged)
    reloaded = cast(
        Rom,
        SimpleNamespace(
            id=9,
            incarnation_token="fixture-incarnation",
            fs_path="GB",
            fs_name="Monster Max.gb",
            is_unidentified=True,
        ),
    )
    recorder = SimpleNamespace(record_worker_item=Mock())
    command = SimpleNamespace(mapping_id=1, expected_revision=2)
    monkeypatch.setattr(
        scan_operation_checkpoint, "current_checkpoint_command", lambda: command
    )
    monkeypatch.setattr(
        scan_write_fence, "current_scan_write_context", lambda: object()
    )
    monkeypatch.setattr(
        scan_operation_checkpoint,
        "MappingReadContext",
        lambda *_: SimpleNamespace(
            validate=lambda: SimpleNamespace(relative_path="GB")
        ),
    )
    monkeypatch.setattr(
        scan_operations_handler, "DBScanOperationsHandler", lambda: recorder
    )
    monkeypatch.setattr(
        scan_collection_finalize, "finalize_completed_game", lambda *_: None
    )

    @protect_identification_completion
    async def identify():
        bind_identification_completion(merged)
        record_identification_completion(reloaded)

    await identify()
    call = recorder.record_worker_item.call_args
    assert call.kwargs["checkpoint"]["rom_id"] == 9
    assert call.kwargs["checkpoint"]["review_facts"]["reasons"] == [
        "no_compatible_candidate"
    ]
    assert call.kwargs["review_facts"]["level"] == "open"
    assert call.kwargs["checkpoint"]["metadata_identified"] is False


def test_completion_fixture_does_not_leave_a_fake_repository_bound():
    from handler import scan_collection_finalize
    from handler.database.scan_operations_handler import DBScanOperationsHandler

    assert scan_collection_finalize.DBScanOperationsHandler is DBScanOperationsHandler
