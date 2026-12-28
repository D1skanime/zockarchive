from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path

import pytest
from tools import phase90_learning_evaluation as tool

from handler.metadata.learning.features import MatchFeatures
from handler.metadata.learning.phase90_arm_evaluation import (
    admit_training_evidence,
    eligibility_report,
)
from handler.metadata.learning.phase90_calibration import calibration_report
from handler.metadata.learning.phase90_contracts import (
    EligibilityVerdict,
    EvidenceLifecycle,
    EvidenceOrigin,
    ReviewReasonCode,
)
from handler.metadata.learning.phase90_evaluator import evaluate
from handler.metadata.learning.phase90_evidence import (
    community_evidence_eligibility,
    personal_evidence_eligibility,
    protected_transfer_veto,
)


@pytest.fixture
def fixture_data():
    return json.loads(tool.DEFAULT_FIXTURE.read_text(encoding="utf-8"))


@pytest.fixture
def negative(fixture_data):
    return admit_training_evidence(fixture_data).personal[1].record


def test_explicit_negative_is_admitted_without_admitting_conflicting_positives(
    negative, fixture_data
):
    assert (
        personal_evidence_eligibility(negative).verdict is EligibilityVerdict.ELIGIBLE
    )
    positive = replace(
        negative, origin=EvidenceOrigin.LOCAL_CORRECTION, is_explicit_negative=False
    )
    assert (
        personal_evidence_eligibility(positive).verdict
        is EligibilityVerdict.EXCLUDED_CONFLICT
    )
    unknown = replace(negative, is_explicit_negative=False, protected_conflicts=())
    assert (
        personal_evidence_eligibility(unknown).verdict
        is EligibilityVerdict.EXCLUDED_ORIGIN
    )
    assert eligibility_report(admit_training_evidence(fixture_data))["personal"][
        "eligible_negative_labels_by_origin"
    ] == {"explicit_counterexample": 1}


@pytest.mark.parametrize(
    "lifecycle",
    [
        EvidenceLifecycle.RETRACTED,
        EvidenceLifecycle.WITHDRAWN,
        EvidenceLifecycle.CONFLICTED,
        EvidenceLifecycle.ROLLED_BACK,
        EvidenceLifecycle.PENDING,
    ],
)
def test_revoked_or_unconfirmed_negative_cannot_enter_training(negative, lifecycle):
    record = replace(negative, lifecycle=lifecycle)
    assert (
        personal_evidence_eligibility(record).verdict
        is EligibilityVerdict.EXCLUDED_LIFECYCLE
    )


def test_personal_precedence_ignores_invalid_evidence(negative):
    community = replace(
        negative,
        origin=EvidenceOrigin.VERIFIED_COMMUNITY,
        is_explicit_negative=False,
        protected_conflicts=(),
        identity=replace(negative.identity, game_identity="other-game"),
        community_generation_token="generation",
        community_projection_token="projection",
    )
    assert (
        community_evidence_eligibility(community, personal_records=[negative]).verdict
        is EligibilityVerdict.EXCLUDED_CONFLICT
    )
    withdrawn = replace(negative, lifecycle=EvidenceLifecycle.RETRACTED)
    assert (
        community_evidence_eligibility(community, personal_records=[withdrawn]).verdict
        is EligibilityVerdict.ELIGIBLE
    )
    stale = replace(community, community_projection_token=None)
    assert (
        community_evidence_eligibility(stale).verdict
        is EligibilityVerdict.EXCLUDED_VERSION
    )


def test_duplicate_and_missing_provenance_do_not_admit_negative(negative):
    duplicate = personal_evidence_eligibility(
        negative,
        seen_independence_keys=frozenset(
            {negative.identity.community_independence_key}
        ),
    )
    assert duplicate.verdict is EligibilityVerdict.EXCLUDED_INDEPENDENCE
    missing = replace(negative, validity_token="")
    assert (
        personal_evidence_eligibility(missing).verdict
        is EligibilityVerdict.EXCLUDED_VERSION
    )


@pytest.mark.parametrize(
    ("field", "reason"),
    [
        ("serial_agrees", ReviewReasonCode.CONFLICTING_SERIAL),
        ("sequel_agrees", ReviewReasonCode.CONFLICTING_SEQUEL),
        ("edition_agrees", ReviewReasonCode.CONFLICTING_EDITION),
        ("region_agrees", ReviewReasonCode.CONFLICTING_REGION),
        ("language_agrees", ReviewReasonCode.CONFLICTING_LANGUAGE),
    ],
)
def test_conflicts_veto_transfer_even_with_high_similarity(negative, field, reason):
    features = MatchFeatures(1.0, 1.0, True, True, True, True, True)
    result = protected_transfer_veto(
        negative.identity,
        negative.identity,
        replace(features, **{field: False}),
        candidate_count=2,
        candidates_complete=True,
    )
    assert result.requires_open
    assert result.reason_codes == (reason,)


def test_platform_and_candidate_shortage_veto_transfer(negative):
    features = MatchFeatures(1.0, 1.0, True, True, True, True, True)
    other_platform = replace(negative.identity, platform_key="another-platform")
    assert protected_transfer_veto(
        negative.identity,
        other_platform,
        features,
        candidate_count=2,
        candidates_complete=True,
    ).reason_codes == (ReviewReasonCode.CONFLICTING_PLATFORM,)
    assert protected_transfer_veto(
        negative.identity,
        negative.identity,
        features,
        candidate_count=0,
        candidates_complete=True,
    ).reason_codes == (ReviewReasonCode.NO_COMPATIBLE_CANDIDATE,)
    assert protected_transfer_veto(
        negative.identity,
        negative.identity,
        features,
        candidate_count=2,
        candidates_complete=False,
    ).reason_codes == (ReviewReasonCode.CANDIDATE_CAP_REACHED,)


def test_frozen_fixture_compares_four_arms_and_keeps_sparse_evidence_honest(
    fixture_data,
):
    report = evaluate(fixture_data)
    assert set(report["arms"]) == {
        "reference",
        "no_transfer",
        "personal",
        "personal_plus_verified_community",
    }
    assert report["no_activation"] is True
    assert report["activation"]["human_approval_required"] is True
    assert report["calibration"]["availability"] == "unavailable"
    assert report["calibration"]["probabilities_reported"] is False
    assert report["active_learning"]["availability"] == "unavailable"
    assert report["review_inputs"]["contains_queue"] is False
    for arm in report["arms"].values():
        assert arm["exact_catalog_excluded"] >= 1
        assert arm["alias_excluded"] >= 1


def test_calibration_uses_only_separate_calibration_outcomes(fixture_data):
    calibration = next(
        row for row in fixture_data["observations"] if row["split"] == "calibration"
    )
    held = next(
        row
        for row in fixture_data["observations"]
        if row["split"] == "held_out"
        and "learned_transfer" in row["strata"]
        and not row["protected_conflicts"]
    )
    calibration_rows = [copy.deepcopy(calibration) for _ in range(5)]
    held_rows = [copy.deepcopy(held) for _ in range(5)]
    for index, row in enumerate(held_rows):
        row["id"] = f"held-{index}"
        row["candidate_basis"][1]["rank_value"] = 0.3
    report = calibration_report(
        {"observations": calibration_rows},
        held_rows,
        {row["id"]: "suggestion" for row in held_rows},
    )
    assert report["availability"] == "available"
    assert report["mapping_basis"] == "calibration_split_only"
    assert report["sample_count"] == 5
    assert sum(item["sample_count"] for item in report["reliability_bins"]) == 5
    excluded = calibration_report(
        {"observations": calibration_rows},
        held_rows,
        {row["id"]: "open" for row in held_rows},
    )
    assert excluded["reason"] == "insufficient_held_out_support"
    assert excluded["probabilities_reported"] is False


@pytest.mark.parametrize(
    "identity_field",
    [
        "game_identity",
        "edition_family",
        "provider_source_identity",
        "community_independence_key",
    ],
)
def test_any_shared_identity_dimension_rejects_cross_split_leakage(
    fixture_data, identity_field
):
    changed = copy.deepcopy(fixture_data)
    changed["observations"][2][identity_field] = changed["observations"][0][
        identity_field
    ]
    with pytest.raises(ValueError, match="identity leaks across splits"):
        evaluate(changed)


def test_mismatched_arm_and_reference_replay_fail_closed(fixture_data):
    changed = copy.deepcopy(fixture_data)
    changed["arms"][1]["candidate_revision"] = "different"
    with pytest.raises(ValueError, match="conditions drift"):
        evaluate(changed)
    changed = copy.deepcopy(fixture_data)
    held = next(row for row in changed["observations"] if row["split"] == "held_out")
    held["resolver_replay"]["expected_level"] = "invalid"
    with pytest.raises(ValueError):
        evaluate(changed)


def test_runner_confines_output_and_rejects_other_fixtures(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    assert tool.output_directory(str(tmp_path / "report")) == tmp_path / "report"
    with pytest.raises(ValueError, match="below TMPDIR"):
        tool.output_directory(str(tmp_path.parent / "outside"))
    with pytest.raises(ValueError, match="only the reviewed"):
        tool.load_fixture(tmp_path / "other.json")
