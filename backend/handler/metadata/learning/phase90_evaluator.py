"""Offline comparison of frozen learning decisions without activation.

The evaluator replays the production resolver against in-memory fixture
adapters. It cannot read a database, rebuild evidence, or write model state.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from math import sqrt
from types import SimpleNamespace
from typing import Any

from .candidates import LearningCandidate
from .ranker import FEATURE_NAMES
from .scan_decision import ScanDecisionResolver
from .scan_decision_models import ScanDecision, ScanSourceEvidence

_ARMS = ("reference", "no_transfer", "personal", "personal_plus_verified_community")
_LEARNED = "learned_transfer"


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
        version = int(kwargs["personal_derived_state_version"])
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
                    selected_features=SimpleNamespace(),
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
            merger=_FixtureMerger(), query_variant_builder=lambda **_: ()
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
        decision = resolver.resolve(repository=repository, source=source)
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
