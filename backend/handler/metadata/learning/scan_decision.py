"""Conservative, provider-neutral decisions for metadata scan consumption.

This module only orders active manual evidence that the repository has already
materialized. It never changes a ROM, fetches a provider or turns a local rank
into a probability. The scan pipeline remains responsible for validating any
provider target before it applies metadata or media.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from .candidates import MAX_CANDIDATES, LearningCandidate
from .evidence_merge import (
    COMMUNITY_PROVIDER_NAMESPACES,
    LearningEvidenceMerger,
    MergedEvidence,
    MergedEvidenceSnapshot,
)
from .features import (
    MatchFeatures,
    extract_features,
    has_dominating_candidate_evidence,
    has_meaningful_context_overlap,
    normalized_context,
    provider_safe_title,
    transliterated_title,
)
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
class LearnedQueryVariant:
    """One bounded lookup input, never an identity or probability claim."""

    provider: str
    title: str
    index: int
    provenance: tuple[str, ...]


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

    def variants_for(self, provider: str) -> tuple[LearnedQueryVariant, ...]:
        """Expose only the precomputed finite lookup attempts for one provider."""
        return tuple(
            variant for variant in self.query_variants if variant.provider == provider
        )

    def as_dict(self) -> dict[str, object]:
        """Expose fields for audit logging without relabeling ranks as scores."""
        result = asdict(self)
        result["level"] = self.level.value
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
            exact = repository.exact_link(
                platform_id=source.platform_id,
                source_context=source.original_source_context,
            )
            candidates = repository.candidates(
                platform_id=source.platform_id,
                source_context=source.original_source_context,
                limit=MAX_CANDIDATES,
            )
            snapshot = self._merger.snapshot(
                personal_candidates=candidates,
                personal_derived_state_version=before.derived_state_version,
                platform_key=source.platform_key,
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

        if exact is not None:
            decision = ScanDecision(
                level=ScanDecisionLevel.EXACT,
                source=source,
                target=ProviderQualifiedTarget(exact.provider, exact.provider_id),
                model_version=before.model_version,
                index_version=before.derived_state_version,
                bounded_candidate_count=0,
                ranked_candidates=(),
                rank_separation=None,
                reasons=("active_exact_context_link",),
            )
            return self._cache_decision(cache_key, decision)

        # A full page cannot tell whether indexed candidates were truncated.
        # Keeping it open avoids ranking an incomplete set.
        if len(candidates) >= MAX_CANDIDATES:
            return self._cache_decision(
                cache_key,
                self._open(
                    source,
                    model_version=before.model_version,
                    index_version=before.derived_state_version,
                    bounded_candidate_count=len(candidates),
                    reasons=("candidate_cap_reached",),
                ),
            )
        decision = self._rank_candidates(source, before, candidates)
        variants = self._query_variants(source, stable_snapshot)
        decision = ScanDecision(
            **{
                **decision.__dict__,
                "query_variants": variants,
            }
        )
        return self._cache_decision(cache_key, decision)

    def _query_variants(
        self, source: ScanSourceEvidence, snapshot: MergedEvidenceSnapshot
    ) -> tuple[LearnedQueryVariant, ...]:
        """Create at most three provider queries, gated by durable source signals."""
        variants: list[LearnedQueryVariant] = []
        providers = set(COMMUNITY_PROVIDER_NAMESPACES)
        providers.update(item.provider for item in snapshot.evidence)
        original = provider_safe_title(source.original_source_context)
        for provider in sorted(providers):
            titles = [(original, ("original_provider_safe_title",))]
            ascii_title = transliterated_title(original)
            if ascii_title:
                titles.append((ascii_title, ("unicode_transliteration",)))
            learned = self._supported_transformation(
                source, provider, snapshot.evidence
            )
            if learned and learned not in {title for title, _ in titles}:
                titles.append((learned, ("independent_learned_transformation",)))
            for index, (title, provenance) in enumerate(titles[:3]):
                key = (
                    source.platform_id,
                    source.normalized_lookup_key,
                    provider,
                    index,
                    *snapshot.cache_token,
                )
                variants.append(
                    self._variant_cache.setdefault(
                        key,
                        LearnedQueryVariant(provider, title, index, provenance),
                    )
                )
        return tuple(variants)

    @staticmethod
    def _supported_transformation(
        source: ScanSourceEvidence,
        provider: str,
        evidence: tuple[MergedEvidence, ...],
    ) -> str | None:
        matching = [item for item in evidence if item.provider == provider]
        by_target: dict[tuple[str, str], list[MergedEvidence]] = {}
        for item in matching:
            if not item.source_context or not item.selected_title:
                continue
            features = extract_features(
                source.original_source_context, item.source_context
            )
            if not all(
                (
                    features.sequel_agrees,
                    features.edition_agrees,
                    features.serial_agrees,
                    features.region_agrees,
                    features.language_agrees,
                )
            ) or not has_meaningful_context_overlap(
                source.original_source_context, item.source_context
            ):
                continue
            by_target.setdefault((item.provider_id, item.selected_title), []).append(
                item
            )
        supported = [
            (target, items)
            for target, items in by_target.items()
            if len({item.independence_key for item in items}) >= 2
        ]
        if len(supported) != 1:
            return None
        return provider_safe_title(supported[0][0][1]) or None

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
                if not has_meaningful_context_overlap(
                    source.original_source_context, candidate.source_context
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
        )
