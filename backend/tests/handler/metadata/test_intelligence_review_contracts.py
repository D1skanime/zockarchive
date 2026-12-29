"""Direct contracts for review reservation and bounded evidence."""

import json
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from handler.auth.permissions import ResolvedPermissions
from handler.metadata.learning import review_selection_guard as guard
from handler.metadata.learning import review_selection_scope as scope
from handler.metadata.learning import review_selection_worker as worker
from handler.metadata.learning.review_detail_queries import _sanitized_facts
from handler.metadata.learning.review_facts import review_facts


@pytest.fixture
def selection_db():
    engine = create_engine("sqlite:///:memory:")
    statements = [
        "create table roms (id integer primary key, platform_id integer, name text, fs_name text)",
        "create table intelligence_review_cases (id integer primary key, rom_id integer, mapping_id integer, platform_id integer, status text, problem_group text, decision json, revision integer)",
        "create table intelligence_review_selection_items (selection_id text, case_id integer, excluded boolean, state text, expected_revision integer, resulting_revision integer)",
        "create table metadata_learning_events (id integer primary key, rom_id integer, kind text, is_active boolean)",
        "create table metadata_learning_model_states (scope_key text)",
        "create table intelligence_review_outbox (id integer primary key, rom_id integer, mapping_id integer, processed boolean, facts json)",
        "create table scan_operation_items (id integer primary key, mapping_id integer, checkpoint json, review_enqueue_failed boolean, review_failure_version integer)",
        "create table intelligence_review_recovery (scan_item_id integer, failure_version integer)",
        "create table platform_storage_mappings (id integer, platform_id integer)",
        "insert into metadata_learning_model_states values ('global')",
        "insert into roms values (7,1,'Asterix','Asterix.gb'), (8,1,'Darkwing Duck','Darkwing.gb')",
        "insert into intelligence_review_cases values (7,7,1,1,'open','no_compatible_candidate','{\"level\":\"open\"}',3), (8,8,1,1,'open','no_compatible_candidate','{\"level\":\"open\"}',4)",
        "insert into intelligence_review_selection_items values ('sel',7,0,'pending',3,null)",
    ]
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
    with Session(engine) as session:
        yield session
    engine.dispose()


def _selection(**kwargs):
    return SimpleNamespace(
        id="sel",
        mode=kwargs.get("mode", "explicit"),
        filters=kwargs.get("filters", {}),
        selected_count=1,
    )


def test_unrelated_outbox_and_case_revision_do_not_block_selection(selection_db):
    selection_db.execute(
        text("update intelligence_review_cases set revision=9 where id=8")
    )
    selection_db.execute(
        text("insert into intelligence_review_outbox values (1,8,1,0,'{}')")
    )
    scope.check_scope(
        selection_db, _selection(), SimpleNamespace(is_admin=True), membership=True
    )


def test_selected_case_revision_and_pending_outbox_fail_closed(selection_db):
    selection_db.execute(
        text("update intelligence_review_cases set revision=4 where id=7")
    )
    with pytest.raises(guard.SelectionChanged, match="membership_changed"):
        scope.check_scope(
            selection_db, _selection(), SimpleNamespace(is_admin=True), membership=True
        )
    selection_db.execute(
        text("update intelligence_review_cases set revision=3 where id=7")
    )
    selection_db.execute(
        text("insert into intelligence_review_outbox values (1,7,1,0,'{}')")
    )
    with pytest.raises(guard.SelectionChanged, match="projection_not_current"):
        scope.check_scope(
            selection_db, _selection(), SimpleNamespace(is_admin=True), membership=True
        )


def test_unknown_authority_and_changed_permissions_fail_closed(
    selection_db, monkeypatch
):
    selection_db.execute(text("delete from metadata_learning_model_states"))
    selection_db.execute(
        text("insert into metadata_learning_events values (1,8,'CONFIRM',1)")
    )
    with pytest.raises(guard.SelectionChanged, match="authority_changed"):
        scope.check_scope(selection_db, _selection(), SimpleNamespace(is_admin=True))
    perms = SimpleNamespace(
        user_id=1,
        is_admin=True,
        grants=[],
        hidden_platform_ids=set(),
        hidden_rom_ids=set(),
    )
    monkeypatch.setattr(guard, "snapshot", lambda session: (object(), 99, 101))
    with pytest.raises(guard.SelectionChanged, match="permission_changed"):
        guard.check_snapshot(
            selection_db,
            SimpleNamespace(permission_digest="old"),
            cast(ResolvedPermissions, perms),
        )


def test_reservation_and_undo_are_revision_bound_and_do_not_create_labels(monkeypatch):
    generation = SimpleNamespace(revision=10)
    item = SimpleNamespace(
        case_id=7, expected_revision=3, resulting_revision=None, state="pending"
    )
    case = SimpleNamespace(id=7, revision=3, reserved_by_selection=None)
    selection = SimpleNamespace(
        id="sel",
        processed_count=0,
        conflict_count=0,
        generation_revision=10,
        state="queued",
    )
    session = Mock()
    session.scalars.side_effect = [
        SimpleNamespace(all=lambda: [item]),
        SimpleNamespace(all=lambda: [case]),
        SimpleNamespace(all=lambda: [item]),
        SimpleNamespace(all=lambda: [case]),
    ]
    monkeypatch.setattr(worker, "check_snapshot", lambda *args: generation)
    monkeypatch.setattr(worker, "check_scope", lambda *args, **kwargs: None)
    monkeypatch.setattr(worker, "_actor", lambda *args: object())
    worker._apply(session, selection, object())
    assert (item.state, case.reserved_by_selection, case.revision, selection.state) == (
        "reserved",
        "sel",
        4,
        "complete",
    )
    worker._undo(session, selection, object())
    assert (item.state, case.reserved_by_selection, case.revision, selection.state) == (
        "undone",
        None,
        5,
        "undone",
    )
    session.add.assert_not_called()
    assert session.scalars.call_args_list[1].args[0]._for_update_arg is not None
    assert session.scalars.call_args_list[3].args[0]._for_update_arg is not None


def test_reservation_refuses_changed_or_already_reserved_case(monkeypatch):
    generation = SimpleNamespace(revision=10)
    items = [
        SimpleNamespace(case_id=7, expected_revision=3, state="pending"),
        SimpleNamespace(case_id=8, expected_revision=4, state="pending"),
    ]
    cases = [
        SimpleNamespace(id=7, revision=4, reserved_by_selection=None),
        SimpleNamespace(id=8, revision=4, reserved_by_selection="other"),
    ]
    session = Mock()
    session.scalars.side_effect = [
        SimpleNamespace(all=lambda: items),
        SimpleNamespace(all=lambda: cases),
    ]
    selection = SimpleNamespace(
        id="sel",
        processed_count=0,
        conflict_count=0,
        generation_revision=10,
        state="queued",
    )
    monkeypatch.setattr(worker, "check_snapshot", lambda *args: generation)
    monkeypatch.setattr(worker, "check_scope", lambda *args, **kwargs: None)
    monkeypatch.setattr(worker, "_actor", lambda *args: object())
    worker._apply(session, selection, object())
    assert [item.state for item in items] == ["conflict", "conflict"]
    assert selection.conflict_count == 2
    assert cases[1].reserved_by_selection == "other"


def test_recovery_copy_is_bounded_and_keeps_original_full_candidate_list():
    candidates = [
        SimpleNamespace(
            target=SimpleNamespace(provider="launchbox", provider_id=str(i)),
            selected_title="long title " * 30,
            rank=i,
            independent_evidence_count=1,
            evidence_event_ids=[i],
            reasons=[],
        )
        for i in range(15)
    ]
    decision = SimpleNamespace(
        level=SimpleNamespace(value="open"),
        model_version="local-profile-v4",
        catalog_versions=[],
        index_version=1,
        origin="ordinary",
        reasons=["no_compatible_candidate"],
        bounded_candidate_count=15,
        ranked_candidates=candidates,
        target=None,
        rank_separation=None,
    )
    full, checkpoint = review_facts(decision)
    assert len(json.dumps(full)) <= 65536
    assert len(json.dumps(checkpoint)) <= 3500
    assert len(full["candidates"]) == 15
    assert len(checkpoint["candidates"]) < 15
    assert checkpoint["candidate_details_truncated"] is True


def test_hidden_candidate_evidence_is_not_exposed_to_non_admin():
    facts = {
        "target": {"provider": "p", "provider_id": "1"},
        "candidates": [
            {
                "provider": "p",
                "provider_id": "1",
                "evidence_event_ids": [99],
                "rank": 0.9,
            }
        ],
        "reasons": ["private"],
    }
    result = _sanitized_facts(
        facts, {}, cast(ResolvedPermissions, SimpleNamespace(is_admin=False))
    )
    assert result["candidates"] == []
    assert result["target"] is None
    assert result["reasons"] is None


def test_filtered_selection_detects_new_matching_member(selection_db):
    selection = _selection(mode="filtered", filters={"platform_id": 1})
    with pytest.raises(guard.SelectionChanged, match="membership_changed"):
        scope.check_scope(
            selection_db, selection, SimpleNamespace(is_admin=True), membership=True
        )


def test_filtered_selection_ignores_unrelated_platform_outbox(selection_db):
    selection = _selection(
        mode="filtered", filters={"platform_id": 1, "search": "Asterix"}
    )
    selection_db.execute(text("insert into roms values (9,2,'Other','Other.gb')"))
    selection_db.execute(
        text("insert into intelligence_review_outbox values (1,9,2,0,'{}')")
    )
    scope.check_scope(
        selection_db, selection, SimpleNamespace(is_admin=True), membership=True
    )


def test_selection_api_maps_conflict_and_missing_to_http_errors():
    from fastapi import HTTPException

    from endpoints.intelligence_review_selection import _respond

    with pytest.raises(HTTPException) as conflict:
        _respond(Mock(side_effect=guard.SelectionChanged("membership_changed")))
    assert (conflict.value.status_code, conflict.value.detail) == (
        409,
        "membership_changed",
    )
    with pytest.raises(HTTPException) as missing:
        _respond(Mock(side_effect=LookupError()))
    assert missing.value.status_code == 404


def test_failed_enqueue_recovery_uses_checkpoint_digest_and_rejects_tampering(
    monkeypatch,
):
    import hashlib
    from contextlib import nullcontext
    from datetime import datetime, timezone

    from handler.database import base_handler
    from handler.metadata.learning.review_reconciliation import recover_failed_enqueues
    from models.intelligence_review import IntelligenceReviewOutbox

    facts = {
        "level": "open",
        "candidates": [{"provider": "launchbox", "provider_id": "18815"}],
    }
    digest = hashlib.sha256(json.dumps(facts, sort_keys=True).encode()).hexdigest()

    def failed_item(identifier, recorded_digest):
        return SimpleNamespace(
            id=identifier,
            checkpoint={"rom_id": identifier, "review_facts": facts},
            review_failure_digest=recorded_digest,
            attempt_id="attempt",
            review_failure_attempt="attempt",
            review_failure_at=datetime.now(timezone.utc),
            review_failure_version=1,
            operation_id="operation",
            mapping_id=1,
        )

    generation = SimpleNamespace(failed_total=0, unrecoverable_total=0)
    session = Mock()
    session.scalar.return_value = generation
    session.execute.return_value.all.return_value = [
        (failed_item(7, digest), None),
        (failed_item(8, "tampered"), None),
    ]
    monkeypatch.setattr(
        base_handler,
        "sync_session",
        SimpleNamespace(begin=lambda: nullcontext(session)),
    )
    result = recover_failed_enqueues()
    outbox = [
        call.args[0]
        for call in session.add.call_args_list
        if isinstance(call.args[0], IntelligenceReviewOutbox)
    ]
    assert result == {"checked": 2, "recovered": 1}
    assert len(outbox) == 1 and outbox[0].rom_id == 7 and outbox[0].facts == facts
    assert (generation.failed_total, generation.unrecoverable_total) == (2, 1)
