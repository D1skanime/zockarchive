"""Direct regressions for accepted mapping-bound folder review behavior."""

from datetime import timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from handler.scan_collection_policy import mapping_binding
from handler.scan_folder_candidate_selection import candidate_matches_selection
from handler.scan_folder_inventory_classify import _outcome
from handler.scan_folder_inventory_results import FolderCandidate, FolderCandidatePage
from handler.scan_folder_inventory_store import create_run
from handler.scan_folder_review_cases import reviewable_folder_work
from models.base import BaseModel, utc_now
from models.scan_folder_decision import ScanFolderDecision, ScanFolderDecisionEvent
from models.scan_folder_inventory import (
    FolderInventoryQuota,
    FolderInventoryRun,
    FolderInventoryWork,
)
from models.storage import PlatformStorageMapping


@pytest.fixture
def inventory_db():
    engine = create_engine("sqlite:///:memory:")
    connection = engine.raw_connection()
    connection.create_function("CHAR_LENGTH", 1, len)
    connection.close()
    BaseModel.metadata.create_all(engine)
    with Session(engine) as session:
        mapping = PlatformStorageMapping(
            id=12,
            platform_id=1,
            storage_root_id=1,
            relative_path="Saturn",
            active=True,
            version=1,
        )
        session.add_all([mapping, FolderInventoryQuota(id=1, used_rows=0)])
        session.add(
            ScanFolderDecision(
                id=1,
                mapping_id=12,
                storage_root_id=1,
                mapping_relative_path="Saturn",
                binding_digest=mapping_binding(mapping),
                relative_path="Game",
                path_digest="a" * 64,
                classifier_version=5,
                structure_digest="f" * 64,
                entry_count=12,
                decision="revoked",
                actor_id=1,
                provenance="local",
                pending_tree=False,
            )
        )
        session.add(
            ScanFolderDecisionEvent(
                id=5,
                decision_id=1,
                decision="revoked",
                actor_id=1,
                provenance="local",
                classifier_version=5,
                structure_digest="f" * 64,
                entry_count=12,
            )
        )
        session.flush()
        yield session, mapping
    engine.dispose()


def add_run(session, mapping, index, watermark):
    run = FolderInventoryRun(
        id=f"{index:064x}",
        actor_id=1,
        mapping_id=12,
        mapping_revision=1,
        binding_digest=mapping_binding(mapping),
        scope="Game",
        classifier_version=5,
        decision_watermark=watermark,
        status="pending",
        generation=1,
        entry_count=0,
        item_count=1,
        complete=False,
        expires_at=utc_now() + timedelta(hours=1),
    )
    session.add(run)
    session.flush()
    return run


def test_stale_decisions_do_not_exhaust_active_limit_but_cannot_be_reviewed(
    inventory_db, monkeypatch
):
    import handler.scan_folder_review as review

    session, mapping = inventory_db
    old = [
        add_run(session, mapping, i, watermark)
        for i, watermark in enumerate((0, 2, 2, 5))
    ]
    run = create_run(session, mapping, 1, "Game", 5, quota=100)
    assert run.decision_watermark == 5
    monkeypatch.setattr(
        review,
        "MappingReadContext",
        lambda *a, **k: SimpleNamespace(validate=lambda: mapping),
    )
    with pytest.raises(ValueError, match="inventory_refresh_required"):
        review.get_review_inventory.__wrapped__(
            12, 1, 1, old[0].id, 1, "Game", None, session=session
        )
    create_run(session, mapping, 1, "Game", 5, quota=100)
    create_run(session, mapping, 1, "Game", 5, quota=100)
    with pytest.raises(ValueError, match="inventory_run_limit"):
        create_run(session, mapping, 1, "Game", 5, quota=100)


def test_pending_choices_not_exposed_as_revocable(inventory_db):
    session, mapping = inventory_db
    run = create_run(session, mapping, 1, "Game", 5, quota=100)
    choices = [
        ("pending", "local_confirmed_single_game"),
        ("validated", "local_confirmed_single_game"),
        ("classified", "local_confirmed_single_game"),
        ("pending_review", "possible_multidisc"),
    ]
    for index, (status, reason) in enumerate(choices, 1):
        session.add(
            FolderInventoryWork(
                run_id=run.id,
                relative_path=f"Game/{index}",
                path_digest=f"{index:064x}",
                state="listing",
                status=status,
                reason=reason,
                cursor=0,
            )
        )
    session.flush()
    found = set(
        session.scalars(
            select(FolderInventoryWork.relative_path).where(
                FolderInventoryWork.run_id == run.id, reviewable_folder_work()
            )
        )
    )
    assert found == {"Game/2", "Game/3", "Game/4"}


@pytest.mark.parametrize(
    ("updates", "platform", "expected"),
    [
        ({"primary": 2}, "gb", ("collection", "independent_platform_files")),
        (
            {"primary": 2, "disc": True, "non_independent": 2},
            "saturn",
            ("uncertain", "mixed_or_multidisc_evidence"),
        ),
        (
            {"descriptors": 1},
            "psx",
            ("specialized", "specialized_group_evidence_required"),
        ),
        ({"directories": 1}, "gb", ("inspect_children", "child_structure_required")),
        (
            {"primary": 1, "other": 1},
            "gb",
            ("uncertain", "mixed_or_multidisc_evidence"),
        ),
        ({"primary": 1}, "ps3", ("specialized", "specialized_group_evidence_required")),
    ],
)
def test_incremental_classification_is_conservative(updates, platform, expected):
    state = {
        "platform_root": False,
        "count": 2,
        "primary": 0,
        "non_independent": 0,
        "disc": False,
        "descriptors": 0,
        "directories": 0,
        "other": 0,
    }
    state.update(updates)
    assert _outcome(state, platform) == expected


def test_snapshot_preserves_nested_identity_and_selection(monkeypatch):
    import handler.scan_folder_candidates as candidates
    import handler.scan_folder_resume as resume
    from handler.scan_folder_conflicts import SourceConflict

    items = (
        FolderCandidate("DE/Monster.gb", "flat", False),
        FolderCandidate("Japan/Monster.gb", "flat", False),
    )
    snapshot = SimpleNamespace(
        mapping_id=2,
        revision=1,
        actor_id=1,
        run_id="a" * 64,
        generation=1,
        scope="",
        selected_file=None,
        reuse_allowed=False,
    )
    context = SimpleNamespace(
        validate=lambda: SimpleNamespace(relative_path="GB"), boundary=lambda: None
    )
    monkeypatch.setattr(candidates, "MappingReadContext", lambda *a: context)
    monkeypatch.setattr(
        candidates,
        "get_folder_candidate_page",
        lambda *a, **k: FolderCandidatePage(2, "", items, None, True, ""),
    )
    monkeypatch.setattr(
        candidates,
        "inspect_folder_conflicts",
        lambda m, r, paths, **k: [SourceConflict(p, "new") for p in paths],
    )
    monkeypatch.setattr(resume, "mark_missing_folder_files", lambda entries: None)
    entries = candidates.snapshot_entries(snapshot)
    assert [(e["logical_fs_path"], e["fs_name"]) for e in entries] == [
        ("GB/DE", "Monster.gb"),
        ("GB/Japan", "Monster.gb"),
    ]
    snapshot.selected_file = "Japan/Monster.gb"
    assert [e["scan_relative_path"] for e in candidates.snapshot_entries(snapshot)] == [
        "Japan/Monster.gb"
    ]
    grouped = FolderCandidate(
        "Disc/Disc 1.iso", "grouped", False, ("Disc 1.iso", "Disc 2.iso")
    )
    assert candidate_matches_selection(grouped, "Disc/Disc 2.iso")
    assert not candidate_matches_selection(grouped, "Other/Disc 2.iso")


def test_promotions_require_delete_and_report_deferred_contract(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from starlette.authentication import AuthCredentials, SimpleUser
    from starlette.middleware.base import BaseHTTPMiddleware

    import endpoints.scan_operations as endpoint
    import endpoints.sockets.scan as scan
    from handler.auth.constants import Scope
    from handler.auth.permissions import ResolvedGrant, ResolvedPermissions
    from handler.scan_operation_commands import db_platform_handler
    from models.permission import PermAction, PermEntity

    class LocalAuth(BaseHTTPMiddleware):
        async def dispatch(self, request, call_next):
            request.scope["auth"] = AuthCredentials([Scope.TASKS_RUN])
            user = SimpleUser("fixture")
            user.id = 1
            request.scope["user"] = user
            grants = (
                frozenset({ResolvedGrant(PermEntity.ROMS, PermAction.DELETE, False)})
                if request.headers.get("x-delete") == "yes"
                else frozenset()
            )
            request.state.permissions = ResolvedPermissions(
                False, 1, grants, frozenset(), frozenset()
            )
            return await call_next(request)

    class NoWrites:
        replay_count = 0

        def replay(self, *args):
            self.replay_count += 1
            return None

        def accept(self, *args):
            pytest.fail("a blocked promotion must not be accepted")

    operations = NoWrites()
    monkeypatch.setattr(endpoint, "operations", operations)
    monkeypatch.setattr(
        db_platform_handler,
        "get_platforms",
        lambda: [SimpleNamespace(id=1, fs_slug="synthetic")],
    )
    monkeypatch.setattr(
        scan,
        "mapping_scan_commands",
        lambda *args, **kwargs: [SimpleNamespace(mapping_id=1)],
    )
    app = FastAPI()
    app.add_middleware(LocalAuth)
    app.include_router(endpoint.router, prefix="/api")
    body = {
        "request_key": "local-probe",
        "platforms": [1],
        "apis": [],
        "filesystem_scope_paths": {"synthetic": "Parent/Child"},
        "collection_promotion": {
            "parent_rom_id": 1,
            "mapping_id": 1,
            "expected_revision": 1,
            "parent_relative_path": "Parent",
            "selected_child_relative_path": "Parent/Child",
        },
    }
    with TestClient(app) as client:
        assert client.post("/api/scan-operations", json=body).status_code == 403
        assert operations.replay_count == 0
        response = client.post(
            "/api/scan-operations", json=body, headers={"x-delete": "yes"}
        )
        assert response.status_code == 409
        assert response.json() == {"detail": "collection_correction_unavailable"}


def test_reused_choice_only_applies_to_fresh_matching_evidence(monkeypatch):
    import json

    import handler.scan_folder_inventory_choices as choices

    work = SimpleNamespace(
        status="validated",
        decision_context=json.dumps({"directories": 0, "count": 12, "primary": 2}),
        subtree_digest="f" * 64,
        relative_path="Game",
        state="revalidate",
        classification=None,
        reason=None,
    )
    run = SimpleNamespace(
        mapping_id=12, mapping_revision=1, classifier_version=5, scope="Game"
    )
    seen = []

    def lookup(mapping, revision, path, evidence, **kwargs):
        seen.append((mapping, revision, path, evidence.digest, evidence.entry_count))
        return "single_game" if evidence.digest == "f" * 64 else None

    monkeypatch.setattr(choices, "get_folder_decision", lookup)
    assert choices.apply_existing_choice(None, run, work) == "single_game"
    assert (work.status, work.classification) == ("classified", "single_game")
    assert seen == [(12, 1, "Game", "f" * 64, 12)]
    work.status = "validated"
    work.subtree_digest = "e" * 64
    assert choices.apply_existing_choice(None, run, work) is None
    assert (work.status, work.classification) == ("pending_review", "uncertain")


def test_existing_nested_rom_without_files_is_reconciled(monkeypatch):
    import handler.scan_folder_resume as resume

    monkeypatch.setattr(resume, "get_rom_ids_with_files", lambda ids: {12})
    entries = [
        {"nested": True, "inventory_existing_rom_id": 11, "inventory_unchanged": True},
        {"nested": True, "inventory_existing_rom_id": 12, "inventory_unchanged": True},
        {"nested": False, "inventory_existing_rom_id": 13, "inventory_unchanged": True},
    ]
    resume.mark_missing_folder_files(entries)
    assert entries[0]["folder_missing_files"] is True
    assert entries[0]["inventory_unchanged"] is False
    assert entries[1]["inventory_unchanged"] is True
    assert entries[2]["inventory_unchanged"] is True


def test_legacy_promotion_fixture_can_be_seeded_without_new_api_admission(inventory_db):
    from endpoints.responses.scan_operations import ScanOperationRequest
    from handler.database.scan_operations_handler import DBScanOperationsHandler
    from handler.scan_operation_commands import canonical_request
    from models.scan_operation import ScanExecutionSlot

    session, _ = inventory_db
    session.add(ScanExecutionSlot(id=1, active_operation_id=None, version=0))
    session.flush()
    intent = {
        "parent_rom_id": 1,
        "mapping_id": 12,
        "expected_revision": 1,
        "parent_relative_path": "Parent",
        "selected_child_relative_path": "Parent/Child",
    }
    request = ScanOperationRequest.model_validate(
        {
            "request_key": "legacy-promotion",
            "platforms": [1],
            "apis": [],
            "collection_promotion": intent,
        }
    )
    command = {
        "request": canonical_request(request),
        "commands": [
            {
                "mapping_id": 12,
                "expected_revision": 1,
                "trigger": "manual",
                "scope": "platform",
                "scan_type": "quick",
                "options": [],
            }
        ],
        "collection_promotion": intent,
    }
    result = DBScanOperationsHandler.accept.__wrapped__(
        DBScanOperationsHandler(), 1, request.request_key, command, session=session
    )
    assert result.state == "accepted"
