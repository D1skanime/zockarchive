"""Report-only calibration for the frozen Phase 90 comparison.

Calibration is fitted only on the dedicated fixture split.  Rank ordering
values remain ordering values unless this module can report sufficient support.
"""

from __future__ import annotations

from math import sqrt
from typing import Any, Mapping

_LEARNED = "learned_transfer"
_MIN_CALIBRATION_SUPPORT = 5
_MIN_HELD_OUT_CALIBRATION_SUPPORT = 5


def calibration_report(
    fixture: dict[str, Any],
    held_out: list[dict[str, Any]],
    replay_levels: Mapping[str, str],
) -> dict[str, Any]:
    """Fit categories on calibration only, then score eligible held-out rows."""
    calibration_rows = [
        row for row in fixture["observations"] if _calibration_eligible(row)
    ]
    eligible_held_out = [
        row
        for row in held_out
        if _held_out_calibration_eligible(row, replay_levels[row["id"]])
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


def _held_out_calibration_eligible(row: dict[str, Any], level: str) -> bool:
    return (
        row.get("lifecycle") == "active"
        and not row.get("protected_conflicts")
        and _LEARNED in row.get("strata", ())
        and "exact_catalog" not in row.get("strata", ())
        and "alias" not in row.get("strata", ())
        and level == "suggestion"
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
