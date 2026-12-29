"""Immutable contracts shared by the conservative scan-decision resolver."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from hashlib import sha256

from .features import MatchFeatures, normalized_context
from .query_variants import LearnedQueryVariant


class ScanDecisionLevel(StrEnum):
    """The only actions a learning consumer may take for one source context."""

    EXACT = "exact"
    SUGGESTION = "suggestion"
    OPEN = "open"


@dataclass(frozen=True)
class ScanSourceEvidence:
    """Immutable scan input with original text kept apart from its lookup key."""

    platform_id: int
    original_source_context: str
    normalized_lookup_key: str
    platform_key: str = ""

    @classmethod
    def from_source_context(
        cls, *, platform_id: int, platform_key: str, source_context: str
    ) -> "ScanSourceEvidence":
        return cls(
            platform_id=platform_id,
            original_source_context=source_context,
            normalized_lookup_key=normalized_context(source_context),
            platform_key=platform_key,
        )


@dataclass(frozen=True)
class ProviderQualifiedTarget:
    """A provider namespace and ID that must be resolved by that provider."""

    provider: str
    provider_id: str


@dataclass(frozen=True)
class RankedCandidateEvidence:
    """One ordered candidate explanation, where rank is not a probability."""

    target: ProviderQualifiedTarget
    source_context: str
    selected_title: str
    rank: float
    independent_evidence_count: int
    features: MatchFeatures
    reasons: tuple[str, ...]
    evidence_event_ids: tuple[int, ...] = ()


@dataclass(frozen=True)
class ScanDecision:
    """Serializable audit record for one bounded, read-only learning decision."""

    level: ScanDecisionLevel
    source: ScanSourceEvidence
    target: ProviderQualifiedTarget | None
    model_version: str | None
    index_version: int | None
    bounded_candidate_count: int
    ranked_candidates: tuple[RankedCandidateEvidence, ...]
    rank_separation: float | None
    reasons: tuple[str, ...]
    query_variants: tuple[LearnedQueryVariant, ...] = ()
    exact_targets: tuple[ProviderQualifiedTarget, ...] = ()
    origin: str = "ordinary"
    reason_code: str | None = None
    catalog_versions: tuple[tuple[int | None, int, str | None], ...] = ()

    def exact_target_for(self, provider: str) -> ProviderQualifiedTarget | None:
        """Return one confirmed target only when that provider is unambiguous."""
        matching = tuple(
            target for target in self.exact_targets if target.provider == provider
        )
        if len(matching) == 1:
            return matching[0]
        if self.level is ScanDecisionLevel.EXACT and self.target is not None:
            return self.target if self.target.provider == provider else None
        return None

    def variants_for(self, provider: str) -> tuple[LearnedQueryVariant, ...]:
        """Expose only the precomputed finite lookup attempts for one provider."""
        return tuple(
            variant for variant in self.query_variants if variant.provider == provider
        )

    def as_dict(self) -> dict[str, object]:
        """Expose bounded audit fields without relabeling ranks as scores."""
        result = asdict(self)
        result.pop("catalog_versions", None)
        for candidate in result["ranked_candidates"]:
            candidate.pop("evidence_event_ids", None)
        result["level"] = self.level.value
        result["source"] = {
            "platform_id": self.source.platform_id,
            "platform_key": self.source.platform_key,
            "context_digest": sha256(
                self.source.original_source_context.encode("utf-8")
            ).hexdigest(),
        }
        result["reason_code"] = self.reason_code or (
            self.reasons[0] if self.reasons else None
        )
        return result
