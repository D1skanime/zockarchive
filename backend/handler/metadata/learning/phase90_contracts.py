"""Immutable, privacy-safe contracts for the offline Phase 90 comparison.

These values describe frozen fixture evidence only. They deliberately do not
load ORM rows or participate in the live scan-decision path.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .scan_decision_models import ScanDecisionLevel


class ExperimentArm(StrEnum):
    """The fixed comparison conditions sharing one held-out candidate basis."""

    REFERENCE = "reference"
    NO_TRANSFER = "no_transfer"
    PERSONAL = "personal"
    PERSONAL_PLUS_VERIFIED_COMMUNITY = "personal_plus_verified_community"


class EvidenceOrigin(StrEnum):
    """The provenance category of offline evidence, never a raw payload."""

    LOCAL_CONFIRMATION = "local_confirmation"
    LOCAL_CORRECTION = "local_correction"
    EXPLICIT_COUNTEREXAMPLE = "explicit_counterexample"
    VERIFIED_COMMUNITY = "verified_community"
    PROPOSED = "proposed"
    UNRESOLVED = "unresolved"


class EvidenceLifecycle(StrEnum):
    """Lifecycle states that control whether evidence may be reused."""

    ACTIVE = "active"
    RETRACTED = "retracted"
    WITHDRAWN = "withdrawn"
    CONFLICTED = "conflicted"
    ROLLED_BACK = "rolled_back"
    PENDING = "pending"


class EligibilityVerdict(StrEnum):
    """A report-only eligibility result for one evidence observation."""

    ELIGIBLE = "eligible"
    EXCLUDED_ORIGIN = "excluded_origin"
    EXCLUDED_LIFECYCLE = "excluded_lifecycle"
    EXCLUDED_CONFLICT = "excluded_conflict"
    EXCLUDED_INDEPENDENCE = "excluded_independence"
    EXCLUDED_VERSION = "excluded_version"


class EvaluationStratum(StrEnum):
    """Held-out strata, kept separate from learned-transfer metrics."""

    LEARNED_TRANSFER = "learned_transfer"
    EXACT_CATALOG = "exact_catalog"
    ALIAS = "alias"
    NON_QUEUE_REPRESENTATIVE = "non_queue_representative"


class CalibrationAvailability(StrEnum):
    """Whether a separately calibrated value can be reported."""

    AVAILABLE = "available"
    INSUFFICIENT_CALIBRATION_SUPPORT = "insufficient_calibration_support"
    INSUFFICIENT_HELD_OUT_SUPPORT = "insufficient_held_out_support"
    NOT_REQUESTED = "not_requested"


class ReviewReasonCode(StrEnum):
    """Bounded reasons for later review preparation, not queue entries."""

    CANDIDATE_CAP_REACHED = "candidate_cap_reached"
    NO_COMPATIBLE_CANDIDATE = "no_compatible_candidate"
    NO_RANK_COMPETITOR = "no_rank_competitor"
    INSUFFICIENT_INDEPENDENT_EVIDENCE = "insufficient_independent_evidence"
    INSUFFICIENT_RANK_SEPARATION = "insufficient_rank_separation"
    DOMINATED_BY_ALTERNATIVE = "dominated_by_alternative"
    CONFLICTING_PLATFORM = "conflicting_platform"
    CONFLICTING_SERIAL = "conflicting_serial"
    CONFLICTING_SEQUEL = "conflicting_sequel"
    CONFLICTING_EDITION = "conflicting_edition"
    CONFLICTING_REGION = "conflicting_region"
    CONFLICTING_LANGUAGE = "conflicting_language"


@dataclass(frozen=True)
class FrozenExperimentManifest:
    """Versions and conditions that must be identical across all four arms."""

    dataset_version: str
    seed: int
    candidate_revision: str
    catalog_generation: str
    model_reference: str
    provider_namespace: str
    metric_definition_version: str
    arms: tuple[ExperimentArm, ...]


@dataclass(frozen=True)
class SafeObservationIdentity:
    """Split-safe identity tokens without source paths or provider payloads."""

    platform_key: str
    provider_namespace: str
    source_digest: str
    game_identity: str
    edition_family: str
    catalog_generation: str
    community_independence_key: str


@dataclass(frozen=True)
class FrozenEvidenceRecord:
    """An immutable evidence row with provenance and revocation tokens."""

    identity: SafeObservationIdentity
    origin: EvidenceOrigin
    lifecycle: EvidenceLifecycle
    split: str
    validity_token: str
    personal_derived_state_token: str | None
    community_generation_token: str | None
    community_projection_token: str | None
    is_explicit_negative: bool
    aliases: tuple[str, ...]
    protected_conflicts: tuple[ReviewReasonCode, ...]


@dataclass(frozen=True)
class FrozenCandidate:
    """A bounded candidate target, whose ordinal rank is not a probability."""

    target_digest: str
    ordinal_rank: int
    rank_value: float
    reason_codes: tuple[ReviewReasonCode, ...]


@dataclass(frozen=True)
class FrozenResolverReplayObservation:
    """Fixture-only inputs and expected result for current resolver replay.

    ``rank_value`` values on candidates remain uncalibrated ordering values.
    A probability belongs only to a separately calibrated report field.
    """

    identity: SafeObservationIdentity
    synthetic_source_context: str
    normalized_lookup_key: str
    model_version: str
    derived_state_token: str
    exact_target_digests: tuple[str, ...]
    personal_candidates: tuple[FrozenCandidate, ...]
    approved_community_facts: tuple[str, ...]
    expected_level: ScanDecisionLevel
    expected_target_digest: str | None
    expected_bounded_candidate_count: int
    expected_reason_codes: tuple[ReviewReasonCode | str, ...]
    calibrated_probability: float | None = None
    calibration_availability: CalibrationAvailability = (
        CalibrationAvailability.NOT_REQUESTED
    )


@dataclass(frozen=True)
class EligibilityResult:
    """Explain why an offline row may or may not enter one comparison arm."""

    verdict: EligibilityVerdict
    reason_codes: tuple[ReviewReasonCode | str, ...]
