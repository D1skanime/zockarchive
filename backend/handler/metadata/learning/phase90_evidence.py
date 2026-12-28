"""Pure eligibility and conflict policy for offline Phase 90 comparisons.

The offline evaluator consumes immutable fixture rows through this module.  It
does not read a database, change lifecycle state, or take part in live scan
resolution.  That keeps the evaluator subject to the same conservative
confirmation, replacement-negative, provenance, and conflict boundaries as
the existing learning lifecycle.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .phase90_contracts import (
    EligibilityResult,
    EligibilityVerdict,
    EvidenceLifecycle,
    EvidenceOrigin,
    FrozenEvidenceRecord,
    ReviewReasonCode,
)

_PERSONAL_POSITIVE_ORIGINS = frozenset(
    {EvidenceOrigin.LOCAL_CONFIRMATION, EvidenceOrigin.LOCAL_CORRECTION}
)
_PERSONAL_NEGATIVE_ORIGIN = EvidenceOrigin.EXPLICIT_COUNTEREXAMPLE


@dataclass(frozen=True)
class EvidenceAdmission:
    """Keep an eligibility result attached to its immutable source row."""

    record: FrozenEvidenceRecord
    result: EligibilityResult


def personal_evidence_eligibility(
    record: FrozenEvidenceRecord,
    *,
    seen_independence_keys: frozenset[str] = frozenset(),
) -> EligibilityResult:
    """Admit only active confirmed personal labels and replacement negatives.

    An explicit counterexample is useful only when it is deliberately marked
    as a replacement negative.  Proposed choices and unselected alternatives
    remain unknown rather than becoming convenient negative training rows.
    """
    provenance_failure = _provenance_failure(record, require_community=False)
    if provenance_failure is not None:
        return provenance_failure
    if record.lifecycle is not EvidenceLifecycle.ACTIVE:
        return _lifecycle_exclusion(record.lifecycle)
    if record.identity.community_independence_key in seen_independence_keys:
        return _exclude(
            EligibilityVerdict.EXCLUDED_INDEPENDENCE,
            "duplicate_independence_key",
        )
    if record.protected_conflicts:
        return _exclude(
            EligibilityVerdict.EXCLUDED_CONFLICT,
            "conflicting_personal_evidence",
        )
    if record.origin in _PERSONAL_POSITIVE_ORIGINS and not record.is_explicit_negative:
        return _eligible()
    if record.origin is _PERSONAL_NEGATIVE_ORIGIN and record.is_explicit_negative:
        return _eligible()
    return _exclude(
        EligibilityVerdict.EXCLUDED_ORIGIN,
        "unconfirmed_or_unknown_personal_evidence",
    )


def community_evidence_eligibility(
    record: FrozenEvidenceRecord,
    *,
    personal_records: Iterable[FrozenEvidenceRecord] = (),
    seen_independence_keys: frozenset[str] = frozenset(),
) -> EligibilityResult:
    """Admit active approved Community facts only after personal precedence.

    Community rows must carry their active generation and projection tokens.
    A conflicting active personal scope wins, matching the merger's rule that
    Community evidence cannot replace a local correction for that context.
    """
    provenance_failure = _provenance_failure(record, require_community=True)
    if provenance_failure is not None:
        return provenance_failure
    if record.lifecycle is not EvidenceLifecycle.ACTIVE:
        return _lifecycle_exclusion(record.lifecycle)
    if record.origin is not EvidenceOrigin.VERIFIED_COMMUNITY:
        return _exclude(
            EligibilityVerdict.EXCLUDED_ORIGIN,
            "unapproved_community_origin",
        )
    if record.identity.community_independence_key in seen_independence_keys:
        return _exclude(
            EligibilityVerdict.EXCLUDED_INDEPENDENCE,
            "duplicate_independence_key",
        )
    if record.protected_conflicts:
        return _exclude(
            EligibilityVerdict.EXCLUDED_CONFLICT,
            "conflicting_community_evidence",
        )
    if any(_personal_contradicts(record, personal) for personal in personal_records):
        return _exclude(
            EligibilityVerdict.EXCLUDED_CONFLICT,
            "personal_precedence_conflict",
        )
    return _eligible()


def admit_personal_evidence(
    records: Iterable[FrozenEvidenceRecord],
) -> tuple[EvidenceAdmission, ...]:
    """Evaluate a deterministic personal arm without silently deduplicating it."""
    seen: set[str] = set()
    admissions: list[EvidenceAdmission] = []
    for record in records:
        result = personal_evidence_eligibility(
            record, seen_independence_keys=frozenset(seen)
        )
        admissions.append(EvidenceAdmission(record, result))
        if result.verdict is EligibilityVerdict.ELIGIBLE:
            seen.add(record.identity.community_independence_key)
    return tuple(admissions)


def admit_community_evidence(
    records: Iterable[FrozenEvidenceRecord],
    *,
    personal_records: Iterable[FrozenEvidenceRecord],
) -> tuple[EvidenceAdmission, ...]:
    """Evaluate Community rows in fixture order with local authority retained."""
    personal = tuple(personal_records)
    seen: set[str] = set()
    admissions: list[EvidenceAdmission] = []
    for record in records:
        result = community_evidence_eligibility(
            record,
            personal_records=personal,
            seen_independence_keys=frozenset(seen),
        )
        admissions.append(EvidenceAdmission(record, result))
        if result.verdict is EligibilityVerdict.ELIGIBLE:
            seen.add(record.identity.community_independence_key)
    return tuple(admissions)


def _provenance_failure(
    record: FrozenEvidenceRecord, *, require_community: bool
) -> EligibilityResult | None:
    identity = record.identity
    if not all(
        (
            identity.platform_key,
            identity.provider_namespace,
            identity.source_digest,
            identity.game_identity,
            identity.edition_family,
            identity.catalog_generation,
            identity.community_independence_key,
            record.validity_token,
        )
    ):
        return _exclude(EligibilityVerdict.EXCLUDED_VERSION, "missing_provenance")
    if require_community:
        if (
            not record.community_generation_token
            or not record.community_projection_token
        ):
            return _exclude(EligibilityVerdict.EXCLUDED_VERSION, "stale_version")
    elif not record.personal_derived_state_token:
        return _exclude(EligibilityVerdict.EXCLUDED_VERSION, "stale_version")
    return None


def _personal_contradicts(
    community: FrozenEvidenceRecord, personal: FrozenEvidenceRecord
) -> bool:
    if personal.lifecycle is not EvidenceLifecycle.ACTIVE:
        return False
    if personal.origin not in _PERSONAL_POSITIVE_ORIGINS | {_PERSONAL_NEGATIVE_ORIGIN}:
        return False
    if personal.identity.platform_key != community.identity.platform_key:
        return False
    if personal.identity.provider_namespace != community.identity.provider_namespace:
        return False
    if personal.identity.source_digest != community.identity.source_digest:
        return False
    return (
        personal.identity.game_identity != community.identity.game_identity
        or personal.identity.edition_family != community.identity.edition_family
    )


def _lifecycle_exclusion(lifecycle: EvidenceLifecycle) -> EligibilityResult:
    reasons = {
        EvidenceLifecycle.RETRACTED: "retracted",
        EvidenceLifecycle.WITHDRAWN: "withdrawn",
        EvidenceLifecycle.CONFLICTED: "conflicting",
        EvidenceLifecycle.ROLLED_BACK: "rolled_back",
        EvidenceLifecycle.PENDING: "unconfirmed",
    }
    return _exclude(EligibilityVerdict.EXCLUDED_LIFECYCLE, reasons[lifecycle])


def _eligible() -> EligibilityResult:
    return EligibilityResult(EligibilityVerdict.ELIGIBLE, ())


def _exclude(
    verdict: EligibilityVerdict, reason: ReviewReasonCode | str
) -> EligibilityResult:
    return EligibilityResult(verdict, (reason,))
