"""Conservative, provider-neutral decisions for metadata scan consumption.

This module only orders active manual evidence that the repository has already
materialized. It never changes a ROM, fetches a provider or turns a local rank
into a probability. The scan pipeline remains responsible for validating any
provider target before it applies metadata or media.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from hashlib import sha256
from typing import TYPE_CHECKING

from .candidates import MAX_CANDIDATES, LearningCandidate
from .evidence_merge import LearningEvidenceMerger
from .features import (
    MatchFeatures,
    extract_features,
    has_candidate_identity_anchor,
    has_dominating_candidate_evidence,
    normalized_context,
)
from .query_variants import LearnedQueryVariant, build_query_variants
from .ranker import LocalLearningRanker

if TYPE_CHECKING:
    from models.metadata_learning import MetadataLearningModelState

    from .repository import MetadataLearningRepository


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


class ScanDecisionResolver:
    """Evaluate only a bounded, version-consistent projection of local evidence."""

    _MIN_RANK_SEPARATION = 0.35

    def __init__(self) -> None:
        self._cache: dict[tuple[object, ...], ScanDecision] = {}
        self._variant_cache: dict[tuple[object, ...], LearnedQueryVariant] = {}
        self._merger = LearningEvidenceMerger()

    def resolve(
        self,
        *,
        repository: MetadataLearningRepository,
        source: ScanSourceEvidence,
    ) -> ScanDecision:
        """Return exact, suggestion or open without leaking a stale local choice.

        Each read is deliberately rechecked against the materialized state
        version. A concurrent confirmation or retraction changes that version,
        making this request fail open instead of applying an incoherent view.
        """
        if not source.normalized_lookup_key:
            return self._open(source, reasons=("missing_source_context",))
        try:
            repository.ensure_current_state()
            before = repository.model_state()
            if before is None or before.derived_state_version is None:
                return self._open(source, reasons=("missing_learning_state",))
            exact_links = self._exact_links_for(repository, source)
            candidates = repository.candidates(
                platform_id=source.platform_id,
                source_context=source.original_source_context,
                limit=MAX_CANDIDATES,
            )
            snapshot = self._merger.snapshot(
                personal_candidates=candidates,
                personal_derived_state_version=before.derived_state_version,
                platform_key=source.platform_key,
                source_context=source.original_source_context,
            )
            after = repository.model_state()
        except Exception:
            return self._open(source, reasons=("learning_state_unavailable",))

        if (
            after is None
            or after.derived_state_version != before.derived_state_version
            or after.model_version != before.model_version
        ):
            return self._open(source, reasons=("learning_state_changed",))

        # Community activation, rollback, retraction, and failed-generation
        # transitions all advance the projection token. Re-read before using it.
        stable_snapshot = self._merger.snapshot(
            personal_candidates=candidates,
            personal_derived_state_version=after.derived_state_version,
            platform_key=source.platform_key,
            source_context=source.original_source_context,
        )
        if stable_snapshot.cache_token != snapshot.cache_token:
            return self._open(source, reasons=("community_snapshot_changed",))

        cache_key = (
            source.platform_id,
            source.normalized_lookup_key,
            before.derived_state_version,
            *stable_snapshot.cache_token,
        )
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        variants = build_query_variants(
            platform_id=source.platform_id,
            normalized_lookup_key=source.normalized_lookup_key,
            source_context=source.original_source_context,
            snapshot=stable_snapshot,
            cache=self._variant_cache,
        )

        exact_targets = self._provider_qualified_exact_targets(exact_links)
        if exact_targets:
            decision = ScanDecision(
                level=ScanDecisionLevel.EXACT,
                source=source,
                # Keep the historic single-target field fail-open. Provider
                # consumers use exact_target_for() so independent confirmed
                # links never become a cross-provider identity assertion.
                target=exact_targets[0] if len(exact_targets) == 1 else None,
                model_version=before.model_version,
                index_version=before.derived_state_version,
                bounded_candidate_count=0,
                ranked_candidates=(),
                rank_separation=None,
                reasons=("active_exact_context_link",),
                exact_targets=exact_targets,
                origin="personal",
                reason_code="active_exact_context_link",
            )
            return self._cache_decision(cache_key, decision)

        # Community provenance can nominate a validated provider fetch only.
        # It never becomes personal learning or a direct ROM assignment.
        community_target, community_reason = self._community_exact_target(
            stable_snapshot.community_exact_reference,
            stable_snapshot.community_exact_reason,
        )
        if community_target is not None:
            return self._cache_decision(
                cache_key,
                ScanDecision(
                    level=ScanDecisionLevel.EXACT,
                    source=source,
                    target=community_target,
                    model_version=before.model_version,
                    index_version=before.derived_state_version,
                    bounded_candidate_count=0,
                    ranked_candidates=(),
                    rank_separation=None,
                    reasons=("community_exact_reference",),
                    exact_targets=(community_target,),
                    origin="community",
                    reason_code="community_exact_reference",
                ),
            )
        if community_reason is not None:
            return self._cache_decision(
                cache_key,
                self._open(
                    source,
                    model_version=before.model_version,
                    index_version=before.derived_state_version,
                    bounded_candidate_count=0,
                    reasons=(community_reason,),
                    origin="community",
                    reason_code=community_reason,
                ),
            )

        # A full page cannot tell whether indexed candidates were truncated.
        # Keeping it open avoids ranking an incomplete set.
        if len(candidates) >= MAX_CANDIDATES:
            return self._cache_decision(
                cache_key,
                self._with_query_variants(
                    self._open(
                        source,
                        model_version=before.model_version,
                        index_version=before.derived_state_version,
                        bounded_candidate_count=len(candidates),
                        reasons=("candidate_cap_reached",),
                    ),
                    variants,
                ),
            )
        decision = self._rank_candidates(source, before, candidates)
        decision = self._with_query_variants(decision, variants)
        return self._cache_decision(cache_key, decision)

    @staticmethod
    def _with_query_variants(
        decision: ScanDecision, variants: tuple[LearnedQueryVariant, ...]
    ) -> ScanDecision:
        return ScanDecision(**{**decision.__dict__, "query_variants": variants})

    @staticmethod
    def _exact_links_for(
        repository: MetadataLearningRepository,
        source: ScanSourceEvidence,
    ) -> tuple[object, ...]:
        """Read provider-qualified links, retaining legacy test-double support."""
        exact_links = getattr(repository, "exact_links", None)
        if callable(exact_links):
            return tuple(
                exact_links(
                    platform_id=source.platform_id,
                    source_context=source.original_source_context,
                )
            )
        exact = repository.exact_link(
            platform_id=source.platform_id,
            source_context=source.original_source_context,
        )
        return (exact,) if exact is not None else ()

    @staticmethod
    def _provider_qualified_exact_targets(
        links: tuple[object, ...],
    ) -> tuple[ProviderQualifiedTarget, ...]:
        """Keep exactly one active target per provider, otherwise fail open."""
        targets_by_provider: dict[str, set[str]] = {}
        for link in links:
            provider = getattr(link, "provider", None)
            provider_id = getattr(link, "provider_id", None)
            if not isinstance(provider, str) or not isinstance(provider_id, str):
                continue
            targets_by_provider.setdefault(provider, set()).add(provider_id)
        return tuple(
            ProviderQualifiedTarget(provider, next(iter(provider_ids)))
            for provider, provider_ids in sorted(targets_by_provider.items())
            if len(provider_ids) == 1
        )

    @staticmethod
    def _community_exact_target(
        reference: object | None,
        reason: str,
    ) -> tuple[ProviderQualifiedTarget | None, str | None]:
        """Admit only the merger's provider-qualified exact projection."""
        if reference is None:
            if reason in {"unsupported_provider", "ambiguous_community_reference"}:
                return None, reason
            return None, None
        provider = getattr(reference, "provider_namespace", None)
        provider_id = getattr(reference, "provider_id", None)
        if not isinstance(provider, str) or not isinstance(provider_id, str):
            return None, "invalid_community_reference"
        if not provider or not provider_id:
            return None, "invalid_community_reference"
        return ProviderQualifiedTarget(provider, provider_id), None

    def _rank_candidates(
        self,
        source: ScanSourceEvidence,
        state: MetadataLearningModelState,
        candidates: tuple[LearningCandidate, ...],
    ) -> ScanDecision:
        model_version = state.model_version
        index_version = state.derived_state_version
        weights = state.coefficients
        trained_at = state.trained_at
        if not isinstance(weights, dict) or not weights:
            return self._open(
                source,
                model_version=model_version,
                index_version=index_version,
                bounded_candidate_count=len(candidates),
                reasons=("missing_ranker_state",),
            )
        ranker = LocalLearningRanker(weights=weights, trained=trained_at is not None)
        entries = self._ranked_entries(source, candidates, ranker)
        if not entries:
            return self._open(
                source,
                model_version=model_version,
                index_version=index_version,
                bounded_candidate_count=len(candidates),
                reasons=("no_compatible_candidate",),
            )
        ranked = tuple(sorted(entries, key=lambda entry: entry.rank, reverse=True))
        leader = ranked[0]
        if len(ranked) < 2:
            return self._open(
                source,
                model_version=model_version,
                index_version=index_version,
                bounded_candidate_count=len(candidates),
                ranked_candidates=ranked,
                reasons=("no_rank_competitor",),
            )
        separation = leader.rank - ranked[1].rank
        conflicts = tuple(
            reason for reason in leader.reasons if reason.startswith("conflicting_")
        )
        dominated = has_dominating_candidate_evidence(
            leader.features, [entry.features for entry in ranked]
        )
        if conflicts:
            reasons = conflicts
        elif leader.independent_evidence_count < 2:
            reasons = ("insufficient_independent_evidence",)
        elif any(reason.startswith("insufficient_") for reason in leader.reasons):
            reasons = tuple(
                reason
                for reason in leader.reasons
                if reason.startswith("insufficient_")
            )
        elif dominated:
            reasons = ("dominated_by_alternative",)
        elif separation < self._MIN_RANK_SEPARATION:
            reasons = ("insufficient_rank_separation",)
        else:
            reasons = ()
        if reasons:
            return self._open(
                source,
                model_version=model_version,
                index_version=index_version,
                bounded_candidate_count=len(candidates),
                ranked_candidates=ranked,
                rank_separation=separation,
                reasons=reasons,
            )
        return ScanDecision(
            level=ScanDecisionLevel.SUGGESTION,
            source=source,
            target=leader.target,
            model_version=model_version,
            index_version=index_version,
            bounded_candidate_count=len(candidates),
            ranked_candidates=ranked,
            rank_separation=separation,
            reasons=("independent_confirmed_contexts", "rank_separated_candidate"),
        )

    def _ranked_entries(
        self,
        source: ScanSourceEvidence,
        candidates: tuple[LearningCandidate, ...],
        ranker: LocalLearningRanker,
    ) -> tuple[RankedCandidateEvidence, ...]:
        grouped: dict[ProviderQualifiedTarget, list[LearningCandidate]] = {}
        for candidate in candidates:
            target = ProviderQualifiedTarget(candidate.provider, candidate.provider_id)
            grouped.setdefault(target, []).append(candidate)
        entries: list[RankedCandidateEvidence] = []
        for target, evidence in grouped.items():
            independent_contexts = {candidate.source_context for candidate in evidence}
            scored: list[RankedCandidateEvidence] = []
            for candidate in evidence:
                features = extract_features(
                    source.original_source_context, candidate.selected_title
                )
                outcome = ranker.score(features, len(independent_contexts))
                reasons = outcome.reasons
                if not has_candidate_identity_anchor(
                    source.original_source_context,
                    candidate.source_context,
                    candidate.selected_title,
                ):
                    reasons = (*reasons, "insufficient_source_context_overlap")
                scored.append(
                    RankedCandidateEvidence(
                        target=target,
                        source_context=candidate.source_context,
                        selected_title=candidate.selected_title,
                        rank=outcome.score,
                        independent_evidence_count=len(independent_contexts),
                        features=features,
                        reasons=reasons,
                    )
                )
            entries.append(max(scored, key=lambda entry: entry.rank))
        return tuple(entries)

    def _cache_decision(
        self, cache_key: tuple[int, str, int], decision: ScanDecision
    ) -> ScanDecision:
        self._cache[cache_key] = decision
        return decision

    @staticmethod
    def _open(
        source: ScanSourceEvidence,
        *,
        model_version: str | None = None,
        index_version: int | None = None,
        bounded_candidate_count: int = 0,
        ranked_candidates: tuple[RankedCandidateEvidence, ...] = (),
        rank_separation: float | None = None,
        reasons: tuple[str, ...],
        origin: str = "ordinary",
        reason_code: str | None = None,
    ) -> ScanDecision:
        return ScanDecision(
            level=ScanDecisionLevel.OPEN,
            source=source,
            target=None,
            model_version=model_version,
            index_version=index_version,
            bounded_candidate_count=bounded_candidate_count,
            ranked_candidates=ranked_candidates,
            rank_separation=rank_separation,
            reasons=reasons,
            origin=origin,
            reason_code=reason_code or reasons[0],
        )
