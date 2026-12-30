"""Behavioral contracts for community selection, authorization and publication."""

from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest

from handler.metadata_catalog import (
    editorial_job,
    editorial_selection_guard,
    publisher_authority,
)
from handler.metadata_catalog.editorial_conflict_membership import parse_conflict_keys
from handler.metadata_catalog.editorial_selection_filters import selection_filters
from handler.metadata_catalog.editorial_selection_guard import EditorialSelectionChanged
from handler.metadata_catalog.publication_service import confirm_publication
from models.client_token import ClientToken
from models.metadata_catalog_selection import CatalogEditorialSelection
from models.user import Role, User


def test_conflict_filters_normalize_provider_and_times():
    result = selection_filters(
        "conflict",
        {
            "provider": "screenscraper",
            "since": "2026-01-01T01:00:00+01:00",
            "until": "2026-01-02T00:00:00+00:00",
            "risk": "unknown",
        },
    )
    assert result["provider"] == "ss"
    assert result["since"] == "2026-01-01T00:00:00+00:00"
    assert result["sort"] == "newest"


@pytest.mark.parametrize(
    "target,filters",
    [
        ("catalog", {"locale": "de-DE"}),
        ("catalog", {"platform": "gb", "platform_missing": True}),
        ("contribution", {"missing": False}),
        ("conflict", {"since": "2026-01-01T00:00:00"}),
        (
            "conflict",
            {
                "since": "2026-01-02T00:00:00+00:00",
                "until": "2026-01-01T00:00:00+00:00",
            },
        ),
        ("conflict", {"risk": "certain"}),
        ("unknown", {}),
    ],
)
def test_invalid_filter_contract_is_rejected(target, filters):
    with pytest.raises(ValueError):
        selection_filters(target, filters)


def test_conflict_keys_preserve_source_identity_and_reject_duplicates():
    identity = "a" * 64
    assert parse_conflict_keys(
        ["evidence:1", "contribution:1", f"identity:{identity}"]
    ) == {
        "evidence": [1],
        "contribution": [1],
        "identity": [identity],
    }
    invalid_cases: tuple[list[int | str], ...] = (
        ["evidence:01"],
        ["evidence:1", "evidence:1"],
        ["identity:abc"],
        ["evidence:0"],
    )
    for invalid in invalid_cases:
        with pytest.raises(ValueError, match="invalid_selection_items"):
            parse_conflict_keys(invalid)


def test_authority_rechecks_active_generation_and_projection(monkeypatch):
    selection = cast(
        CatalogEditorialSelection,
        SimpleNamespace(
            actor_id=1,
            credential_id=None,
            permission_digest="current",
            namespace="sample",
            generation_id=7,
            projection_version=2,
        ),
    )
    monkeypatch.setattr(
        editorial_selection_guard, "check_live_authority", lambda *args: object()
    )
    monkeypatch.setattr(
        editorial_selection_guard, "permission_digest", lambda _: "current"
    )
    generation = SimpleNamespace(id=7, community_projection_version=2)
    monkeypatch.setattr(
        editorial_selection_guard,
        "_active_generation",
        lambda *args, **kwargs: generation,
    )
    editorial_selection_guard.check_authority(Mock(), selection)
    generation.id = 8
    with pytest.raises(EditorialSelectionChanged, match="selection_generation_changed"):
        editorial_selection_guard.check_authority(Mock(), selection)
    generation.id = 7
    generation.community_projection_version = 3
    with pytest.raises(EditorialSelectionChanged, match="selection_generation_changed"):
        editorial_selection_guard.check_authority(Mock(), selection)


def test_live_authority_rejects_disabled_and_expired_credentials(monkeypatch):
    actor = SimpleNamespace(id=1, enabled=True, username="owner")
    token = SimpleNamespace(
        user_id=1,
        scopes="users.read users.write",
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    session = Mock()
    session.get.side_effect = lambda model, _: (
        actor if model is User else token if model is ClientToken else None
    )
    monkeypatch.setattr(
        editorial_selection_guard, "METADATA_CATALOG_CURATION_ENABLED", True
    )
    monkeypatch.setattr(
        editorial_selection_guard, "METADATA_CATALOG_CURATION_OWNER_USERNAME", "owner"
    )
    monkeypatch.setattr(
        editorial_selection_guard,
        "resolve_permissions",
        lambda *args, **kwargs: SimpleNamespace(allows=lambda *args, **kwargs: True),
    )
    with pytest.raises(EditorialSelectionChanged, match="selection_authority_changed"):
        editorial_selection_guard.check_live_authority(session, 1, 9)
    actor.enabled = False
    with pytest.raises(EditorialSelectionChanged, match="selection_authority_changed"):
        editorial_selection_guard.check_live_authority(session, 1, None)


def test_publisher_must_be_enabled_configured_owner_and_admin(monkeypatch):
    actor = SimpleNamespace(enabled=True, role=Role.ADMIN, username="publisher")
    session = Mock()
    session.get.return_value = actor
    selection = cast(CatalogEditorialSelection, SimpleNamespace(actor_id=3))
    monkeypatch.setattr(
        publisher_authority, "check_authority", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(publisher_authority, "METADATA_CATALOG_CURATION_ENABLED", True)
    monkeypatch.setattr(
        publisher_authority, "METADATA_CATALOG_CURATION_OWNER_USERNAME", "publisher"
    )
    publisher_authority.check_publisher_authority(session, selection)
    actor.username = "other"
    with pytest.raises(EditorialSelectionChanged, match="publisher_authority_required"):
        publisher_authority.check_publisher_authority(session, selection)


def test_job_confirmation_is_idempotent_and_rejects_different_revision(monkeypatch):
    session = Mock()
    selection = SimpleNamespace(id="selection")
    existing = SimpleNamespace(selection_revision=5)
    session.scalar.return_value = existing
    monkeypatch.setattr(
        editorial_job,
        "sync_session",
        SimpleNamespace(begin=lambda: nullcontext(session)),
    )
    monkeypatch.setattr(
        editorial_job, "owned_selection", lambda *args, **kwargs: selection
    )
    monkeypatch.setattr(editorial_job, "job_response", lambda job: {"id": "job-1"})
    assert editorial_job.confirm_job(1, None, "selection", 5, 2) == {"id": "job-1"}
    assert editorial_job.confirm_job(1, None, "selection", 5, 2) == {"id": "job-1"}
    session.add.assert_not_called()
    with pytest.raises(EditorialSelectionChanged, match="selection_preview_changed"):
        editorial_job.confirm_job(1, None, "selection", 6, 2)


@pytest.mark.parametrize(
    "mode,confirmed,release,error",
    [
        ("other", True, "release", "invalid_publication_mode"),
        ("delta", False, "release", "publication_base_context_not_confirmed"),
        ("delta", True, "../release", "invalid_publication_release_id"),
    ],
)
def test_publication_requires_valid_mode_public_context_and_release(
    mode, confirmed, release, error
):
    with pytest.raises(ValueError, match=error):
        confirm_publication(1, None, "selection", 1, 1, release, confirmed, mode)


def test_undo_request_is_idempotent_and_checks_job_state(monkeypatch):
    session = Mock()
    job = SimpleNamespace(
        id="job",
        state="complete",
        cursor_id=8,
        cursor_key="9",
        error_code=None,
        failed_stage=None,
    )
    selection = SimpleNamespace(state="executing")
    monkeypatch.setattr(
        editorial_job,
        "sync_session",
        SimpleNamespace(begin=lambda: nullcontext(session)),
    )
    monkeypatch.setattr(
        editorial_job, "_owned_job", lambda *args, **kwargs: (job, selection)
    )
    monkeypatch.setattr(
        editorial_job, "job_response", lambda current: {"state": current.state}
    )
    assert editorial_job.start_undo(1, None, "job") == {"state": "undo_queued"}
    assert selection.state == "undoing"
    assert (job.cursor_id, job.cursor_key) == (0, "")
    assert editorial_job.start_undo(1, None, "job") == {"state": "undo_queued"}
    assert session.add.call_count == 1
    job.state = "running"
    with pytest.raises(EditorialSelectionChanged, match="editorial_job_not_finished"):
        editorial_job.start_undo(1, None, "job")


def test_package_finalization_rejects_changed_generation_and_source(monkeypatch):
    from handler.metadata_catalog import publication_worker
    from models.metadata_catalog import CatalogGenerationState

    generation = SimpleNamespace(
        state=CatalogGenerationState.ACTIVE, manifest_digest="base"
    )
    selection = SimpleNamespace(
        id="selection",
        state="publishing",
        revision=3,
        preview_revision=3,
        preview_attempt=2,
        preview_action="package_preview",
        package_global_revision=4,
        package_namespace_revision=5,
    )
    job = SimpleNamespace(
        generation_id=7,
        base_manifest_digest="base",
        selection_id="selection",
        selection_revision=3,
        preview_attempt=2,
        kind="contribution_delta",
        global_projection_revision=4,
        namespace_revision=5,
        namespace="sample",
    )
    session = Mock()
    session.get.return_value = generation
    monkeypatch.setattr(
        publication_worker, "check_publisher_authority", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        publication_worker, "lock_global_projection_revision", lambda _: 4
    )
    monkeypatch.setattr(publication_worker, "lock_namespace_revision", lambda *_: 5)
    publication_worker._check_current(session, job, selection, lock_generation=True)
    generation.manifest_digest = "new-base"
    with pytest.raises(EditorialSelectionChanged, match="publication_preview_changed"):
        publication_worker._check_current(session, job, selection, lock_generation=True)
    generation.manifest_digest = "base"
    monkeypatch.setattr(publication_worker, "lock_namespace_revision", lambda *_: 6)
    with pytest.raises(EditorialSelectionChanged, match="selection_sources_changed"):
        publication_worker._check_current(session, job, selection, lock_generation=True)


def test_semantic_withdrawal_suppresses_duplicate_but_preserves_independent_source():
    from handler.metadata_catalog.community_retractions import (
        community_evidence_independence_key_for,
        is_retracted_community_evidence,
    )
    from models.metadata_catalog import (
        CatalogCommunityEvidence,
        CatalogCommunityIdentityLink,
    )

    identity = CatalogCommunityIdentityLink(
        identity_namespace="igdb", identity_value="game-1"
    )
    evidence = CatalogCommunityEvidence(
        evidence_key="local-key",
        platform_key="gb",
        provider_namespace="igdb",
        provider_id="id-1",
        original_context={"title": "Example"},
        provenance={"source_namespace": "upstream", "source_release": "one"},
        revision=1,
    )
    key = community_evidence_independence_key_for(evidence, identity)
    assert is_retracted_community_evidence(
        evidence,
        identity,
        dataset_namespace="other-package",
        retracted_keys=set(),
        retracted_independence_keys={key},
    )
    evidence.provenance = {"source_namespace": "independent", "source_release": "one"}
    assert not is_retracted_community_evidence(
        evidence,
        identity,
        dataset_namespace="other-package",
        retracted_keys=set(),
        retracted_independence_keys={key},
    )
    assert is_retracted_community_evidence(
        evidence,
        identity,
        dataset_namespace="other-package",
        retracted_keys={"local-key"},
        retracted_independence_keys=set(),
    )


def test_confirm_job_requires_current_authority_and_executable_preview(monkeypatch):
    session = Mock()
    session.scalar.return_value = None
    selection = SimpleNamespace(
        id="selection",
        state="ready",
        revision=5,
        preview_revision=5,
        preview_attempt=2,
        preview_counts={"eligible": 2},
        preview_action="reserve_review",
        selected_count=2,
    )
    monkeypatch.setattr(
        editorial_job,
        "sync_session",
        SimpleNamespace(begin=lambda: nullcontext(session)),
    )
    monkeypatch.setattr(
        editorial_job, "owned_selection", lambda *args, **kwargs: selection
    )
    check = Mock()
    monkeypatch.setattr(editorial_job, "check_authority", check)
    monkeypatch.setattr(
        editorial_job,
        "job_response",
        lambda job: {"state": job.state, "action": job.action},
    )
    assert editorial_job.confirm_job(1, None, "selection", 5, 2) == {
        "state": "queued",
        "action": "reserve_review",
    }
    assert selection.state == "executing"
    assert check.call_count == 1
    selection.state = "ready"
    selection.preview_revision = 4
    with pytest.raises(EditorialSelectionChanged, match="selection_preview_changed"):
        editorial_job.confirm_job(1, None, "selection", 5, 2)
    selection.preview_revision = 5
    selection.preview_action = "package_preview"
    with pytest.raises(
        EditorialSelectionChanged, match="selection_action_not_executable"
    ):
        editorial_job.confirm_job(1, None, "selection", 5, 2)


def test_undo_batch_reports_later_edits_and_stale_generation_without_mutation(
    monkeypatch,
):
    from handler.metadata_catalog import editorial_job_undo

    result = SimpleNamespace(
        task_id=11, task_revision=1, source_key="entry", undo_outcome=None
    )
    task = SimpleNamespace(id=11, job_id="job", state="active", revision=2)
    session = Mock()
    session.scalars.side_effect = [Mock(all=lambda: [result]), Mock(all=lambda: [task])]
    job = SimpleNamespace(
        id="job",
        actor_id=1,
        cursor_key="",
        undo_conflicts=0,
        undo_processed=0,
        state="undoing",
    )
    selection = SimpleNamespace(
        namespace="sample", generation_id=7, projection_version=1, state="undoing"
    )
    monkeypatch.setattr(
        editorial_job_undo, "check_authority", lambda *args, **kwargs: None
    )
    generation = SimpleNamespace(id=7, community_projection_version=1)
    monkeypatch.setattr(
        editorial_job_undo, "_active_generation", lambda *args, **kwargs: generation
    )
    assert editorial_job_undo.undo_job_batch(session, job, selection) is False
    assert result.undo_outcome == "conflict"
    assert task.state == "active"
    assert job.undo_conflicts == 1
    generation.id = 8
    task.revision = 1
    result.undo_outcome = None
    session.scalars.side_effect = [Mock(all=lambda: [result]), Mock(all=lambda: [task])]
    assert editorial_job_undo.undo_job_batch(session, job, selection) is False
    assert result.undo_outcome == "generation_changed"
    assert task.state == "active"
    assert job.undo_conflicts == 2
