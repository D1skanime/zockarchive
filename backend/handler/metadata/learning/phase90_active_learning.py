"""Report-only Active Learning and review-input projections for Phase 90."""

from __future__ import annotations

from hashlib import sha256
from math import sqrt
from typing import Any

from .phase90_review_inputs import (
    ReviewPriorityInput,
    priority_key,
    project_review_input,
    serialize_review_input,
    uncertainty_key,
)

_MIN_POLICY_PLATFORM_STRATA = 3


def review_input_report(
    fixture: dict[str, Any], rows: list[dict[str, Any]]
) -> dict[str, Any]:
    """Project bounded review rationale only, never a queue or label."""
    inputs = _review_inputs(fixture, rows)
    return {
        "report_only": True,
        "contains_queue": False,
        "contains_assignment": False,
        "contains_probability": False,
        "inputs": [serialize_review_input(item) for item in inputs],
    }


def active_learning_report(
    fixture: dict[str, Any], rows: list[dict[str, Any]]
) -> dict[str, Any]:
    """Compare policies only when the fixture has enough labelled strata."""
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
    names = ("reasoned_priority", "seeded_random", "uncertainty_only")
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
            "policies": {name: _unavailable_policy(name) for name in names},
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
        if row["id"] not in selected_ids and "learned_transfer" in row.get("strata", ())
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


def _top_candidate_correct(row: dict[str, Any]) -> bool:
    candidates = sorted(row["candidate_basis"], key=lambda item: item["ordinal_rank"])
    return bool(candidates) and candidates[0]["target_digest"] == row["target_digest"]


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


def _seeded_key(seed: int, identifier: str) -> str:
    return sha256(f"{seed}:{identifier}".encode()).hexdigest()
