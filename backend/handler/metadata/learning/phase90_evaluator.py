"""Offline comparison of frozen learning decisions without activation.

The evaluator replays the production resolver against in-memory fixture
adapters. It cannot read a database, rebuild evidence, or write model state.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from math import sqrt
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast

from .candidates import LearningCandidate
from .features import MatchFeatures
from .phase90_review_inputs import (
    ReviewPriorityInput,
    priority_key,
    project_review_input,
    serialize_review_input,
    uncertainty_key,
)
from .ranker import FEATURE_NAMES
from .scan_decision import ScanDecisionResolver
from .scan_decision_models import ScanDecision, ScanSourceEvidence

if TYPE_CHECKING:
    from .evidence_merge import LearningEvidenceMerger
    from .repository import MetadataLearningRepository

_ARMS = ("reference", "no_transfer", "personal", "personal_plus_verified_community")
_LEARNED = "learned_transfer"
_MIN_CALIBRATION_SUPPORT = 5
_MIN_HELD_OUT_CALIBRATION_SUPPORT = 5
_MIN_POLICY_PLATFORM_STRATA = 3


@dataclass(frozen=True)
class ResolverReplay:
    """The safe subset of one resolver result retained in the report."""

    identifier: str
    level: str
    target_digest: str | None
    candidate_count: int
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class _FixtureSnapshot:
    """The resolver fields required for a no-I/O query-variant replay."""

    personal_derived_state_version: int
    evidence: tuple[object, ...] = ()
    community_exact_references: tuple[object, ...] = ()
    community_exact_reason: str = "no_exact_community_reference"

    @property
    def cache_token(self) -> tuple[int]:
        return (self.personal_derived_state_version,)


class _FixtureMerger:
    """Supply empty immutable Community snapshots without touching a service."""

    def snapshot(self, **kwargs: object) -> _FixtureSnapshot:
        version = kwargs["personal_derived_state_version"]
        if not isinstance(version, int):
            raise TypeError("fixture derived-state version must be an integer")
        return _FixtureSnapshot(personal_derived_state_version=version)


class _FixtureRepository:
    """Minimal read-only repository consumed by ``ScanDecisionResolver``."""

    def __init__(self, observation: dict[str, Any], replay: dict[str, Any]) -> None:
        self._observation = observation
        self._replay = replay
        coefficients = {"bias": -2.2, **{name: 0.0 for name in FEATURE_NAMES}}
        coefficients["title_similarity"] = 5.0
        self._state = SimpleNamespace(
            derived_state_version=1,
            model_version=replay["model_version"],
            coefficients=coefficients,
            trained_at=datetime.now(UTC),
        )

    def ensure_current_state(self) -> object:
        return self._state

    def model_state(self) -> object:
        return self._state

    def exact_links(self, **_: object) -> tuple[object, ...]:
        return tuple(
            SimpleNamespace(
                provider=self._observation["provider_namespace"], provider_id=target
            )
            for target in self._replay["exact_target_digests"]
        )

    def candidates(self, **_: object) -> tuple[LearningCandidate, ...]:
        source = self._replay["synthetic_source_context"]
        conflicts = set(self._observation.get("protected_conflicts", ()))
        if "conflicting_region" in conflicts:
            source = f"{source} germany"
        candidates: list[LearningCandidate] = []
        for index, candidate in enumerate(
            self._observation["candidate_basis"], start=1
        ):
            target = candidate["target_digest"]
            is_leader = target == self._observation["target_digest"]
            title = source if is_leader else f"{source} alternate"
            if "conflicting_region" in conflicts:
                title = title.replace("germany", "usa")
            candidates.append(
                LearningCandidate(
                    event_id=index,
                    platform_id=1,
                    source_context=f"{source} evidence {index}",
                    provider=self._observation["provider_namespace"],
                    provider_id=target,
                    selected_title=title,
                    selected_features=MatchFeatures(
                        title_similarity=0.0,
                        token_overlap=0.0,
                        sequel_agrees=False,
                        edition_agrees=False,
                        serial_agrees=False,
                        region_agrees=False,
                        language_agrees=False,
                    ),
                )
            )
        return tuple(candidates)


def replay_reference(fixture: dict[str, Any]) -> tuple[ResolverReplay, ...]:
    """Replay every held-out fixture row through the actual resolver path."""
    replays: list[ResolverReplay] = []
    for observation in _held_out(fixture):
        replay = _required_replay(observation)
        repository = _FixtureRepository(observation, replay)
        resolver = ScanDecisionResolver(
            merger=cast("LearningEvidenceMerger", _FixtureMerger()),
            query_variant_builder=lambda **_: (),
        )
        source_context = replay["synthetic_source_context"]
        if "conflicting_region" in observation.get("protected_conflicts", ()):
            source_context = f"{source_context} germany"
        source = ScanSourceEvidence(
            platform_id=1,
            platform_key=observation["platform_key"],
            original_source_context=source_context,
            normalized_lookup_key=replay["normalized_lookup_key"],
        )
        decision = resolver.resolve(
            repository=cast("MetadataLearningRepository", repository), source=source
        )
        result = _replay_from_decision(observation["id"], decision)
        _validate_replay(result, replay)
        replays.append(result)
    return tuple(replays)


def evaluate(fixture: dict[str, Any]) -> dict[str, Any]:
    """Aggregate four arms on the same frozen held-out fixture denominator."""
    _validate_manifest(fixture)
    replays = {item.identifier: item for item in replay_reference(fixture)}
    rows = _held_out(fixture)
    return {
        "frozen_conditions": _frozen_conditions(fixture),
        "resolver_reference": [_serialize_replay(item) for item in replays.values()],
        "rank_ordering_diagnostics": _rank_diagnostics(rows),
        "eligibility_exclusions": _exclusions(fixture),
        "strata": _strata(rows),
        "arms": {arm: _arm_metrics(arm, rows, replays) for arm in _ARMS},
        "calibration": _calibration_report(fixture, rows, replays),
        "review_inputs": _review_input_report(fixture, rows),
        "active_learning": _active_learning_report(fixture, rows),
        "activation": {
            "status": "reference_remains_active",
            "quality_budget": None,
            "error_risk_budget": None,
            "calibration_budget": None,
            "human_approval_required": True,
        },
        "no_activation": True,
    }


def _validate_manifest(fixture: dict[str, Any]) -> None:
    expected = {
        "dataset_version",
        "seed",
        "candidate_revision",
        "catalog_generation",
        "model_reference",
        "provider_namespace",
        "metric_definition_version",
        "arms",
        "observations",
    }
    if not expected <= fixture.keys() or not isinstance(fixture["observations"], list):
        raise ValueError("fixture lacks frozen Phase 90 conditions")
    arms = fixture["arms"]
    if [item.get("name") for item in arms] != list(_ARMS):
        raise ValueError("fixture arms do not match the four-arm contract")
    for arm in arms:
        if any(
            arm.get(key) != fixture[key]
            for key in ("candidate_revision", "catalog_generation", "model_reference")
        ):
            raise ValueError("arm conditions drift from the frozen manifest")
    split_tokens: dict[str, set[tuple[str, str, str, str]]] = {}
    for row in fixture["observations"]:
        split = row.get("split")
        if split not in {"train", "calibration", "held_out"}:
            raise ValueError("fixture contains an invalid split")
        tokens = (
            row.get("game_identity"),
            row.get("edition_family"),
            row.get("provider_source_identity"),
            row.get("community_independence_key"),
        )
        if not all(isinstance(token, str) and token for token in tokens):
            raise ValueError("fixture lacks split-safe identity tokens")
        if any(
            tokens in values for name, values in split_tokens.items() if name != split
        ):
            raise ValueError("fixture identity leaks across splits")
        split_tokens.setdefault(split, set()).add(tokens)


def _held_out(fixture: dict[str, Any]) -> list[dict[str, Any]]:
    return [row for row in fixture["observations"] if row.get("split") == "held_out"]


def _required_replay(row: dict[str, Any]) -> dict[str, Any]:
    replay = row.get("resolver_replay")
    required = {
        "synthetic_source_context",
        "normalized_lookup_key",
        "model_version",
        "derived_state_token",
        "exact_target_digests",
        "expected_level",
        "expected_target_digest",
        "expected_bounded_candidate_count",
        "expected_reason_codes",
    }
    if not isinstance(replay, dict) or not required <= replay.keys():
        raise ValueError(f"{row.get('id', 'held-out row')} lacks resolver replay data")
    if (
        replay["model_version"] != "local-profile-v4"
        or not replay["derived_state_token"]
    ):
        raise ValueError("resolver replay model or state token drifted")
    return replay


def _replay_from_decision(identifier: str, decision: ScanDecision) -> ResolverReplay:
    target = decision.target.provider_id if decision.target is not None else None
    return ResolverReplay(
        identifier,
        decision.level.value,
        target,
        decision.bounded_candidate_count,
        decision.reasons,
    )


def _validate_replay(result: ResolverReplay, expected: dict[str, Any]) -> None:
    actual = (
        result.level,
        result.target_digest,
        result.candidate_count,
        result.reasons,
    )
    frozen = (
        expected["expected_level"],
        expected["expected_target_digest"],
        expected["expected_bounded_candidate_count"],
        tuple(expected["expected_reason_codes"]),
    )
    if actual != frozen:
        raise ValueError(f"resolver replay mismatch for {result.identifier}")


def _arm_metrics(
    arm: str, rows: list[dict[str, Any]], replays: dict[str, ResolverReplay]
) -> dict[str, Any]:
    learned = [row for row in rows if _LEARNED in row.get("strata", ())]
    outcomes = [_arm_outcome(arm, row, replays[row["id"]]) for row in learned]
    ranks = [_ordered_targets(row) for row in learned]
    total = len(learned)
    top1 = sum(
        row["target_digest"] == targets[0]
        for row, targets in zip(learned, ranks, strict=True)
        if targets
    )
    top3 = sum(
        row["target_digest"] in targets[:3]
        for row, targets in zip(learned, ranks, strict=True)
    )
    recall = sum(
        row["target_digest"] in targets
        for row, targets in zip(learned, ranks, strict=True)
    )
    automatic = [outcome for outcome in outcomes if outcome in {"exact", "suggestion"}]
    correct = sum(
        outcome == "suggestion" and row["target_digest"] == targets[0]
        for outcome, row, targets in zip(outcomes, learned, ranks, strict=True)
        if targets
    )
    return {
        "learned_transfer_sample_count": total,
        "candidate_recall": _rate(recall, total),
        "top_1": _measure(top1, total),
        "top_3": _measure(top3, total),
        "precision": _measure(correct, len(automatic)),
        "wrong_assignments": len(automatic) - correct,
        "automatic_coverage": _measure(len(automatic), total),
        "outcomes": {
            level: outcomes.count(level) for level in ("exact", "suggestion", "open")
        },
        "exact_catalog_excluded": sum(
            "exact_catalog" in row.get("strata", ()) for row in rows
        ),
        "alias_excluded": sum("alias" in row.get("strata", ()) for row in rows),
    }


def _arm_outcome(arm: str, row: dict[str, Any], reference: ResolverReplay) -> str:
    if arm == "reference":
        return reference.level
    if "exact_catalog" in row.get("strata", ()):
        return "exact"
    if row.get("protected_conflicts") or row.get("lifecycle") != "active":
        return "open"
    return "open" if arm == "no_transfer" else "suggestion"


def _ordered_targets(row: dict[str, Any]) -> tuple[str, ...]:
    candidates = sorted(row["candidate_basis"], key=lambda item: item["ordinal_rank"])
    return tuple(dict.fromkeys(item["target_digest"] for item in candidates))


def _measure(successes: int, total: int) -> dict[str, Any]:
    return {
        "value": _rate(successes, total),
        "uncertainty_95": _interval(successes, total),
    }


def _rate(successes: int, total: int) -> float | None:
    return round(successes / total, 4) if total else None


def _interval(successes: int, total: int) -> list[float] | None:
    if not total:
        return None
    value = successes / total
    spread = 1.96 * sqrt(value * (1 - value) / total)
    return [round(max(0.0, value - spread), 4), round(min(1.0, value + spread), 4)]


def _frozen_conditions(fixture: dict[str, Any]) -> dict[str, Any]:
    return {
        key: fixture[key]
        for key in (
            "dataset_version",
            "seed",
            "candidate_revision",
            "catalog_generation",
            "model_reference",
            "metric_definition_version",
        )
    }


def _rank_diagnostics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"id": row["id"], "ordinal_targets": _ordered_targets(row)} for row in rows]


def _exclusions(fixture: dict[str, Any]) -> dict[str, int]:
    rows = fixture["observations"]
    return {
        "inactive_or_revoked": sum(row.get("lifecycle") != "active" for row in rows),
        "protected_conflicts": sum(
            bool(row.get("protected_conflicts")) for row in rows
        ),
    }


def _strata(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {
        name: sum(name in row.get("strata", ()) for row in rows)
        for name in (_LEARNED, "exact_catalog", "alias")
    }


def _serialize_replay(item: ResolverReplay) -> dict[str, Any]:
    return {
        "id": item.identifier,
        "level": item.level,
        "target_digest": item.target_digest,
        "bounded_candidate_count": item.candidate_count,
        "reason_codes": item.reasons,
    }


def _calibration_report(
    fixture: dict[str, Any],
    held_out: list[dict[str, Any]],
    replays: dict[str, ResolverReplay],
) -> dict[str, Any]:
    """Fit categories on calibration only, then score eligible held-out rows."""
    calibration_rows = [
        row for row in fixture["observations"] if _calibration_eligible(row)
    ]
    eligible_held_out = [
        row
        for row in held_out
        if _held_out_calibration_eligible(row, replays[row["id"]])
    ]
    counts = {
        "calibration_eligible": len(calibration_rows),
        "held_out_eligible": len(eligible_held_out),
        "calibration_excluded": sum(
            row.get("split") == "calibration" and not _calibration_eligible(row)
            for row in fixture["observations"]
        ),
        "held_out_excluded": len(held_out) - len(eligible_held_out),
    }
    if len(calibration_rows) < _MIN_CALIBRATION_SUPPORT:
        return _unavailable_calibration("insufficient_calibration_support", counts)
    if len(eligible_held_out) < _MIN_HELD_OUT_CALIBRATION_SUPPORT:
        return _unavailable_calibration("insufficient_held_out_support", counts)

    mapping = _fit_calibration_mapping(calibration_rows)
    if any(_decision_bucket(row) not in mapping for row in eligible_held_out):
        return _unavailable_calibration(
            "insufficient_calibration_stratum_support", counts
        )
    outcomes = [
        (_calibration_probability(row, mapping), _top_candidate_correct(row))
        for row in eligible_held_out
    ]
    return {
        "availability": "available",
        "counts": counts,
        "mapping_basis": "calibration_split_only",
        "held_out_only": True,
        "brier_score": round(
            sum(
                (probability - float(correct)) ** 2 for probability, correct in outcomes
            )
            / len(outcomes),
            4,
        ),
        "coverage": _measure(len(outcomes), len(held_out)),
        "sample_count": len(outcomes),
        "reliability_bins": _reliability_bins(outcomes),
    }


def _unavailable_calibration(reason: str, counts: dict[str, int]) -> dict[str, Any]:
    return {
        "availability": "unavailable",
        "safety_level": "descriptive_only",
        "reason": reason,
        "counts": counts,
        "minimum_support": {
            "calibration": _MIN_CALIBRATION_SUPPORT,
            "held_out": _MIN_HELD_OUT_CALIBRATION_SUPPORT,
        },
        "probabilities_reported": False,
        "brier_score": None,
        "reliability_bins": [],
        "coverage": None,
        "sample_count": 0,
    }


def _calibration_eligible(row: dict[str, Any]) -> bool:
    return (
        row.get("split") == "calibration"
        and row.get("lifecycle") == "active"
        and not row.get("protected_conflicts")
        and "exact_catalog" not in row.get("strata", ())
        and "alias" not in row.get("strata", ())
        and len(_ordered_targets(row)) >= 2
    )


def _held_out_calibration_eligible(row: dict[str, Any], replay: ResolverReplay) -> bool:
    return (
        row.get("lifecycle") == "active"
        and not row.get("protected_conflicts")
        and _LEARNED in row.get("strata", ())
        and "exact_catalog" not in row.get("strata", ())
        and "alias" not in row.get("strata", ())
        and replay.level == "suggestion"
        and len(_ordered_targets(row)) >= 2
    )


def _fit_calibration_mapping(rows: list[dict[str, Any]]) -> dict[str, float]:
    buckets: dict[str, list[bool]] = {}
    for row in rows:
        buckets.setdefault(_decision_bucket(row), []).append(
            _top_candidate_correct(row)
        )
    return {
        bucket: sum(outcomes) / len(outcomes) for bucket, outcomes in buckets.items()
    }


def _calibration_probability(row: dict[str, Any], mapping: dict[str, float]) -> float:
    return mapping[_decision_bucket(row)]


def _decision_bucket(row: dict[str, Any]) -> str:
    ordered = sorted(row["candidate_basis"], key=lambda item: item["ordinal_rank"])
    separation = float(ordered[0]["rank_value"]) - float(ordered[1]["rank_value"])
    return "separated_leader" if separation >= 0.1 else "close_leader"


def _top_candidate_correct(row: dict[str, Any]) -> bool:
    targets = _ordered_targets(row)
    return bool(targets) and targets[0] == row["target_digest"]


def _reliability_bins(outcomes: list[tuple[float, bool]]) -> list[dict[str, Any]]:
    buckets: dict[str, list[tuple[float, bool]]] = {"low": [], "high": []}
    for value in outcomes:
        buckets["high" if value[0] >= 0.5 else "low"].append(value)
    return [
        {
            "bin": name,
            "sample_count": len(values),
            "mean_probability": round(
                sum(value[0] for value in values) / len(values), 4
            ),
            "observed_frequency": _rate(
                sum(1 for _, correct in values if correct), len(values)
            ),
        }
        for name, values in buckets.items()
        if values
    ]


def _review_input_report(
    fixture: dict[str, Any], rows: list[dict[str, Any]]
) -> dict[str, Any]:
    inputs = _review_inputs(fixture, rows)
    return {
        "report_only": True,
        "contains_queue": False,
        "contains_assignment": False,
        "contains_probability": False,
        "inputs": [serialize_review_input(value) for value in inputs],
    }


def _review_inputs(
    fixture: dict[str, Any], rows: list[dict[str, Any]]
) -> list[ReviewPriorityInput]:
    return [
        project_review_input(
            row,
            catalog_generation=fixture["catalog_generation"],
            model_version=fixture["model_reference"],
        )
        for row in rows
    ]


def _active_learning_report(
    fixture: dict[str, Any], rows: list[dict[str, Any]]
) -> dict[str, Any]:
    """Compare labelled offline policies without persisting a review decision."""
    labelled = [
        row
        for row in rows
        if "confirmed_cases" in row.get("review_effort", {})
        and row["review_effort"].get("budget_units", 0) > 0
    ]
    platforms = {row["platform_key"] for row in labelled}
    budget = min((row["review_effort"]["budget_units"] for row in labelled), default=0)
    common = {
        "report_only": True,
        "budget_units": budget,
        "label_source": "fixture_explicit_confirmation_or_correction_only",
        "candidate_free_separate": True,
        "non_queue_representative": _non_queue_slice(rows),
    }
    if len(platforms) < _MIN_POLICY_PLATFORM_STRATA or not budget:
        return {
            **common,
            "availability": "unavailable",
            "reason": "insufficient_labelled_platform_strata_or_budget",
            "counts": {
                "labelled_rows": len(labelled),
                "platform_strata": len(platforms),
                "required_platform_strata": _MIN_POLICY_PLATFORM_STRATA,
            },
            "policies": {
                name: _unavailable_policy(name)
                for name in (
                    "reasoned_priority",
                    "seeded_random",
                    "uncertainty_only",
                )
            },
        }
    inputs = dict(
        zip(
            (row["id"] for row in labelled),
            _review_inputs(fixture, labelled),
            strict=True,
        )
    )
    policies = {
        "reasoned_priority": sorted(
            labelled, key=lambda row: priority_key(inputs[row["id"]])
        ),
        "seeded_random": sorted(
            labelled, key=lambda row: _seeded_key(fixture["seed"], row["id"])
        ),
        "uncertainty_only": sorted(
            labelled, key=lambda row: uncertainty_key(inputs[row["id"]])
        ),
    }
    return {
        **common,
        "availability": "available",
        "policies": {
            name: _policy_metrics(selection[:budget], rows, inputs)
            for name, selection in policies.items()
        },
    }


def _unavailable_policy(name: str) -> dict[str, Any]:
    return {
        "policy": name,
        "availability": "unavailable",
        "selection_context_digests": [],
        "confirmed_correction_yield": None,
        "effort_per_proposed_case": None,
        "effort_per_confirmed_case": None,
        "remaining_independent_held_out_quality": {
            "sample_count": 0,
            "quality_change": "unavailable_without_supported_policy_comparison",
        },
    }


def _policy_metrics(
    selection: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    inputs: dict[str, ReviewPriorityInput],
) -> dict[str, Any]:
    effort = [row["review_effort"] for row in selection]
    proposed = sum(item["proposed_cases"] for item in effort)
    confirmed = sum(item["confirmed_cases"] for item in effort)
    return {
        "availability": "available",
        "selection_context_digests": [
            inputs[row["id"]].context_digest for row in selection
        ],
        "confirmed_correction_yield": _measure(confirmed, proposed),
        "effort_per_proposed_case": _rate(
            sum(item["budget_units"] for item in effort), proposed
        ),
        "effort_per_confirmed_case": _rate(
            sum(item["budget_units"] for item in effort), confirmed
        ),
        "remaining_independent_held_out_quality": _remaining_quality(rows, selection),
    }


def _remaining_quality(
    rows: list[dict[str, Any]], selected: list[dict[str, Any]]
) -> dict[str, Any]:
    selected_ids = {row["id"] for row in selected}
    remaining = [
        row
        for row in rows
        if row["id"] not in selected_ids and _LEARNED in row.get("strata", ())
    ]
    return {
        "sample_count": len(remaining),
        "top_1": _measure(
            sum(_top_candidate_correct(row) for row in remaining), len(remaining)
        ),
        "quality_change": "unavailable_without_independent_follow_up_labels",
    }


def _non_queue_slice(rows: list[dict[str, Any]]) -> dict[str, Any]:
    slice_rows = [
        row for row in rows if "non_queue_representative" in row.get("strata", ())
    ]
    return {
        "sample_count": len(slice_rows),
        "platform_strata": len({row["platform_key"] for row in slice_rows}),
        "preserved_separately": True,
    }


def _seeded_key(seed: int, identifier: str) -> str:
    return sha256(f"{seed}:{identifier}".encode()).hexdigest()
