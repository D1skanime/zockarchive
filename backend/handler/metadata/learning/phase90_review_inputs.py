"""Privacy-safe inputs for a future review surface, without creating one.

The Phase 90 evaluator projects only bounded diagnostics from frozen fixture
observations. It deliberately does not retain source text, paths, provider
payloads, identities, assignments, labels, or a review queue.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import Any

from .phase90_contracts import ReviewReasonCode


@dataclass(frozen=True)
class ReviewPriorityInput:
    """A bounded diagnostic projection, not a task or classification result."""

    context_digest: str
    reason_codes: tuple[str, ...]
    candidate_state: str
    compatible_candidate_count: int
    rank_separation_bucket: str
    conflict_type: str | None
    evidence_origin: str
    independence_category: str
    recurrence_digest: str
    diversity_bucket: str
    model_version: str
    catalog_generation: str


def project_review_input(
    row: dict[str, Any], *, catalog_generation: str, model_version: str
) -> ReviewPriorityInput:
    """Project bounded diagnostics while preserving candidate-free states."""
    candidates = row.get("candidate_basis", ())
    distinct_targets = tuple(
        dict.fromkeys(item["target_digest"] for item in candidates)
    )
    conflicts = tuple(sorted(str(item) for item in row.get("protected_conflicts", ())))
    candidate_state = _candidate_state(distinct_targets, row)
    reason_codes = _reason_codes(candidate_state, conflicts, row)
    return ReviewPriorityInput(
        context_digest=_digest(row.get("source_digest", "")),
        reason_codes=reason_codes,
        candidate_state=candidate_state,
        compatible_candidate_count=len(distinct_targets),
        rank_separation_bucket=_rank_separation_bucket(candidates),
        conflict_type=conflicts[0] if conflicts else None,
        evidence_origin=str(row.get("origin", "unknown")),
        independence_category=_independence_category(row),
        recurrence_digest=_digest(
            f"{row.get('platform_key', '')}:{row.get('community_independence_key', '')}"
        ),
        diversity_bucket=str(row.get("platform_key", "unknown")),
        model_version=model_version,
        catalog_generation=catalog_generation,
    )


def serialize_review_input(value: ReviewPriorityInput) -> dict[str, Any]:
    """Return the only report representation allowed outside this module."""
    return asdict(value)


def priority_key(value: ReviewPriorityInput) -> tuple[int, int, str]:
    """Return an explainable ordering key, never a probability or assignment."""
    unresolved = value.candidate_state != "compatible_candidates"
    conflict = value.conflict_type is not None
    close_rank = value.rank_separation_bucket == "close"
    return (int(conflict or unresolved), int(close_rank), value.context_digest)


def uncertainty_key(value: ReviewPriorityInput) -> tuple[int, int, str]:
    """Return simple uncertainty ordering without elevating candidate-free rows."""
    comparable = value.candidate_state == "compatible_candidates"
    close_rank = value.rank_separation_bucket == "close"
    return (int(not comparable), int(not close_rank), value.context_digest)


def _candidate_state(targets: tuple[str, ...], row: dict[str, Any]) -> str:
    if not targets:
        return "no_compatible_candidate"
    if row.get("candidate_cap_reached"):
        return "candidate_cap_reached"
    if len(targets) == 1:
        return "no_rank_competitor"
    return "compatible_candidates"


def _reason_codes(
    candidate_state: str, conflicts: tuple[str, ...], row: dict[str, Any]
) -> tuple[str, ...]:
    reasons: list[str] = list(conflicts)
    state_reason = {
        "no_compatible_candidate": ReviewReasonCode.NO_COMPATIBLE_CANDIDATE.value,
        "candidate_cap_reached": ReviewReasonCode.CANDIDATE_CAP_REACHED.value,
        "no_rank_competitor": ReviewReasonCode.NO_RANK_COMPETITOR.value,
    }.get(candidate_state)
    if state_reason:
        reasons.append(state_reason)
    if _rank_separation_bucket(row.get("candidate_basis", ())) == "close":
        reasons.append(ReviewReasonCode.INSUFFICIENT_RANK_SEPARATION.value)
    return tuple(dict.fromkeys(reasons))


def _rank_separation_bucket(
    candidates: tuple[dict[str, Any], ...] | list[dict[str, Any]],
) -> str:
    ordered = sorted(candidates, key=lambda item: item["ordinal_rank"])
    if len(ordered) < 2:
        return "unavailable"
    separation = float(ordered[0]["rank_value"]) - float(ordered[1]["rank_value"])
    return "close" if separation < 0.1 else "separated"


def _independence_category(row: dict[str, Any]) -> str:
    if row.get("origin") == "verified_community":
        return "verified_community_independent"
    if row.get("origin") in {"local_confirmation", "local_correction"}:
        return "local_independent"
    return "unconfirmed_or_counterexample"


def _digest(value: str) -> str:
    return f"sha256:{sha256(value.encode()).hexdigest()}"
