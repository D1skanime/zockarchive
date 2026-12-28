"""Arm-specific evidence admission and scoring for the offline Phase 90 report.

This module is deliberately separate from the resolver replay.  The reference
arm records the existing resolver unchanged, while experimental arms use the
same frozen candidate basis only after immutable evidence has passed the
provenance, lifecycle, independence, and protected-context policies.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Any

from .features import MatchFeatures
from .phase90_contracts import (
    EligibilityVerdict,
    EvidenceLifecycle,
    EvidenceOrigin,
    FrozenEvidenceRecord,
    ReviewReasonCode,
    SafeObservationIdentity,
)
from .phase90_evidence import (
    EvidenceAdmission,
    admit_community_evidence,
    admit_personal_evidence,
    protected_transfer_veto,
)

_LEARNED = "learned_transfer"
_ARMS = ("reference", "no_transfer", "personal", "personal_plus_verified_community")


@dataclass(frozen=True)
class ArmOutcome:
    """One arm result derived from frozen candidates and admitted evidence."""

    level: str
    targets: tuple[str, ...]
    reason_codes: tuple[str, ...]


@dataclass(frozen=True)
class AdmittedEvidence:
    """Training-only evidence available to transfer arms in this evaluation."""

    personal: tuple[EvidenceAdmission, ...]
    community: tuple[EvidenceAdmission, ...]

    @property
    def personal_count(self) -> int:
        return sum(
            item.result.verdict is EligibilityVerdict.ELIGIBLE for item in self.personal
        )

    @property
    def community_count(self) -> int:
        return sum(
            item.result.verdict is EligibilityVerdict.ELIGIBLE
            for item in self.community
        )


def admit_training_evidence(fixture: dict[str, Any]) -> AdmittedEvidence:
    """Admit only train-split records, keeping test and calibration independent."""
    records = tuple(
        _record_from_row(row)
        for row in fixture["observations"]
        if row.get("split") == "train"
    )
    personal = admit_personal_evidence(records)
    admitted_personal = tuple(
        item.record
        for item in personal
        if item.result.verdict is EligibilityVerdict.ELIGIBLE
    )
    community = admit_community_evidence(records, personal_records=admitted_personal)
    return AdmittedEvidence(personal=personal, community=community)


def evaluate_arms(
    rows: list[dict[str, Any]],
    reference_levels: dict[str, str],
    evidence: AdmittedEvidence,
) -> dict[str, dict[str, Any]]:
    """Score every arm from its own policy result, never a shared rank label."""
    return {arm: _arm_metrics(arm, rows, reference_levels, evidence) for arm in _ARMS}


def eligibility_report(evidence: AdmittedEvidence) -> dict[str, Any]:
    """Expose admissions and exclusions without serializing raw fixture content."""
    return {
        "training_split_only": True,
        "personal": {
            "admissions": _admission_counts(evidence.personal),
            "eligible_negative_labels_by_origin": _eligible_negative_label_counts(
                evidence.personal
            ),
        },
        "community": _admission_counts(evidence.community),
    }


def _arm_metrics(
    arm: str,
    rows: list[dict[str, Any]],
    reference_levels: dict[str, str],
    evidence: AdmittedEvidence,
) -> dict[str, Any]:
    learned = [row for row in rows if _LEARNED in row.get("strata", ())]
    outcomes = [
        _arm_outcome(arm, row, reference_levels[row["id"]], evidence) for row in learned
    ]
    eligible = [item for item in outcomes if item.level != "excluded"]
    automatic = [item for item in eligible if item.level in {"exact", "suggestion"}]
    top1 = sum(
        row["target_digest"] == item.targets[0]
        for row, item in zip(learned, outcomes, strict=True)
        if item.targets
    )
    top3 = sum(
        row["target_digest"] in item.targets[:3]
        for row, item in zip(learned, outcomes, strict=True)
    )
    recall = sum(
        row["target_digest"] in item.targets
        for row, item in zip(learned, outcomes, strict=True)
    )
    correct = sum(
        item.level == "suggestion"
        and bool(item.targets)
        and row["target_digest"] == item.targets[0]
        for row, item in zip(learned, outcomes, strict=True)
    )
    return {
        "learned_transfer_sample_count": len(eligible),
        "excluded_held_out_rows": len(outcomes) - len(eligible),
        "candidate_recall": _rate(recall, len(eligible)),
        "top_1": _measure(top1, len(eligible)),
        "top_3": _measure(top3, len(eligible)),
        "precision": _measure(correct, len(automatic)),
        "wrong_assignments": len(automatic) - correct,
        "automatic_coverage": _measure(len(automatic), len(eligible)),
        "outcomes": {
            level: sum(item.level == level for item in eligible)
            for level in ("exact", "suggestion", "open")
        },
        "decision_reasons": {
            row["id"]: list(item.reason_codes)
            for row, item in zip(learned, outcomes, strict=True)
        },
        "exact_catalog_excluded": sum(
            "exact_catalog" in row.get("strata", ()) for row in rows
        ),
        "alias_excluded": sum("alias" in row.get("strata", ()) for row in rows),
    }


def _arm_outcome(
    arm: str,
    row: dict[str, Any],
    reference_level: str,
    evidence: AdmittedEvidence,
) -> ArmOutcome:
    if arm == "reference":
        return ArmOutcome(
            reference_level, _ordered_targets(row), ("resolver_reference",)
        )
    if arm == "no_transfer":
        return ArmOutcome("open", (), ("transfer_disabled",))
    admitted = evidence.personal_count
    if arm == "personal_plus_verified_community":
        admitted += evidence.community_count
    if not admitted:
        return ArmOutcome("open", (), ("no_eligible_transfer_evidence",))
    source = _identity_from_row(row)
    targets = _ordered_targets(row)
    veto = protected_transfer_veto(
        source,
        _candidate_identity(source, targets[0]) if targets else source,
        _features_from_conflicts(row.get("protected_conflicts", ())),
        candidate_count=len(targets),
        candidates_complete=bool(targets),
    )
    if not veto.may_rank:
        return ArmOutcome("open", (), tuple(str(item) for item in veto.reason_codes))
    return ArmOutcome("suggestion", targets, ("eligible_transfer_evidence",))


def _record_from_row(row: dict[str, Any]) -> FrozenEvidenceRecord:
    """Reject a fixture row missing the contract fields used by admission."""
    try:
        return FrozenEvidenceRecord(
            identity=_identity_from_row(row),
            origin=EvidenceOrigin(row["origin"]),
            lifecycle=EvidenceLifecycle(row["lifecycle"]),
            split=str(row["split"]),
            validity_token=_required_text(row, "validity_token"),
            personal_derived_state_token=_optional_text(
                row, "personal_derived_state_token"
            ),
            community_generation_token=_optional_text(
                row, "community_generation_token"
            ),
            community_projection_token=_optional_text(
                row, "community_projection_token"
            ),
            is_explicit_negative=bool(row["is_explicit_negative"]),
            aliases=tuple(row.get("aliases", ())),
            protected_conflicts=tuple(
                ReviewReasonCode(item) for item in row.get("protected_conflicts", ())
            ),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(
            f"fixture evidence row {row.get('id', '<unknown>')} is invalid"
        ) from error


def _identity_from_row(row: dict[str, Any]) -> SafeObservationIdentity:
    return SafeObservationIdentity(
        platform_key=_required_text(row, "platform_key"),
        provider_namespace=_required_text(row, "provider_namespace"),
        source_digest=_required_text(row, "source_digest"),
        game_identity=_required_text(row, "game_identity"),
        edition_family=_required_text(row, "edition_family"),
        catalog_generation=_required_text(
            row, "catalog_generation", allow_manifest=True
        ),
        community_independence_key=_required_text(row, "community_independence_key"),
    )


def _candidate_identity(
    source: SafeObservationIdentity, target: str
) -> SafeObservationIdentity:
    return SafeObservationIdentity(
        platform_key=source.platform_key,
        provider_namespace=source.provider_namespace,
        source_digest=target,
        game_identity=target,
        edition_family=source.edition_family,
        catalog_generation=source.catalog_generation,
        community_independence_key=target,
    )


def _required_text(
    row: dict[str, Any], key: str, *, allow_manifest: bool = False
) -> str:
    value = row.get(key)
    if allow_manifest and not value:
        value = row.get("catalog_generation", "fixture-catalog-generation")
    if not isinstance(value, str) or not value:
        raise ValueError(f"missing required fixture field: {key}")
    return value


def _optional_text(row: dict[str, Any], key: str) -> str | None:
    value = row.get(key)
    if value is not None and (not isinstance(value, str) or not value):
        raise ValueError(f"invalid optional fixture field: {key}")
    return value


def _features_from_conflicts(conflicts: object) -> MatchFeatures:
    codes = set(conflicts) if isinstance(conflicts, list | tuple) else set()
    return MatchFeatures(
        title_similarity=1.0,
        token_overlap=1.0,
        serial_agrees="conflicting_serial" not in codes,
        sequel_agrees="conflicting_sequel" not in codes,
        edition_agrees="conflicting_edition" not in codes,
        region_agrees="conflicting_region" not in codes,
        language_agrees="conflicting_language" not in codes,
    )


def _ordered_targets(row: dict[str, Any]) -> tuple[str, ...]:
    candidates = sorted(row["candidate_basis"], key=lambda item: item["ordinal_rank"])
    return tuple(dict.fromkeys(item["target_digest"] for item in candidates))


def _admission_counts(admissions: tuple[EvidenceAdmission, ...]) -> dict[str, int]:
    counts: dict[str, int] = {"eligible": 0}
    for admission in admissions:
        verdict = admission.result.verdict.value
        counts[verdict] = counts.get(verdict, 0) + 1
    return counts


def _eligible_negative_label_counts(
    admissions: tuple[EvidenceAdmission, ...],
) -> dict[str, int]:
    """Report only aggregate explicit-negative admission evidence."""
    counts: dict[str, int] = {}
    for admission in admissions:
        if (
            admission.result.verdict is EligibilityVerdict.ELIGIBLE
            and admission.record.is_explicit_negative
        ):
            origin = admission.record.origin.value
            counts[origin] = counts.get(origin, 0) + 1
    return counts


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
