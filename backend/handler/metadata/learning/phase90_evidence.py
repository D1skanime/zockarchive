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

from .features import MatchFeatures
from .phase90_contracts import (
    EligibilityResult,
    EligibilityVerdict,
    EvidenceLifecycle,
    EvidenceOrigin,
    FrozenEvidenceRecord,
    ReviewReasonCode,
    SafeObservationIdentity,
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


@dataclass(frozen=True)
class TransferVeto:
    """Describe whether ordering must stop before a transfer suggestion."""

    requires_open: bool
    reason_codes: tuple[ReviewReasonCode | str, ...]

    @property
    def may_rank(self) -> bool:
        """Only an empty veto permits later ordinal ranking."""
        return not self.requires_open


def personal_evidence_eligibility(
    record: FrozenEvidenceRecord,
    *,
    seen_independence_keys: frozenset[str] = frozenset(),
) -> EligibilityResult:
    """Admit only active confirmed personal labels and replacement negatives.

    An explicit counterexample is useful only when it is deliberately marked
    as a replacement negative. Its protected conflict explains the replacement
    and remains available to veto later transfer. Proposed choices and
    unselected alternatives remain unknown rather than becoming convenient
    negative training rows.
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
    if record.origin is _PERSONAL_NEGATIVE_ORIGIN and record.is_explicit_negative:
        return _eligible()
    if record.protected_conflicts:
        return _exclude(
            EligibilityVerdict.EXCLUDED_CONFLICT,
            "conflicting_personal_evidence",
        )
    if record.origin in _PERSONAL_POSITIVE_ORIGINS and not record.is_explicit_negative:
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


def protected_transfer_veto(
    source: SafeObservationIdentity,
    candidate: SafeObservationIdentity,
    features: MatchFeatures,
    *,
    candidate_count: int,
    candidates_complete: bool,
) -> TransferVeto:
    """Stop unsafe transfer before ordinal rank or similarity is considered."""
    if not candidates_complete:
        return TransferVeto(True, (ReviewReasonCode.CANDIDATE_CAP_REACHED,))
    if candidate_count == 0:
        return TransferVeto(True, (ReviewReasonCode.NO_COMPATIBLE_CANDIDATE,))
    if candidate_count == 1:
        return TransferVeto(True, (ReviewReasonCode.NO_RANK_COMPETITOR,))
    if source.platform_key != candidate.platform_key:
        return TransferVeto(True, (ReviewReasonCode.CONFLICTING_PLATFORM,))
    for conflict, agrees in (
        (ReviewReasonCode.CONFLICTING_SERIAL, features.serial_agrees),
        (ReviewReasonCode.CONFLICTING_SEQUEL, features.sequel_agrees),
        (ReviewReasonCode.CONFLICTING_EDITION, features.edition_agrees),
        (ReviewReasonCode.CONFLICTING_REGION, features.region_agrees),
        (ReviewReasonCode.CONFLICTING_LANGUAGE, features.language_agrees),
    ):
        if not agrees:
            return TransferVeto(True, (conflict,))
    return TransferVeto(False, ())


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
    if (
        personal_evidence_eligibility(personal).verdict
        is not EligibilityVerdict.ELIGIBLE
    ):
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
