"""Conservative, provider-neutral decisions for metadata scan consumption.

This module only orders active manual evidence that the repository has already
materialized. It never changes a ROM, fetches a provider or turns a local rank
into a probability. The scan pipeline remains responsible for validating any
provider target before it applies metadata or media.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import TYPE_CHECKING

from .candidates import MAX_CANDIDATES, LearningCandidate
from .features import (
    extract_features,
    has_candidate_identity_anchor,
    has_dominating_candidate_evidence,
)
from .query_variants import (
    BoundedLearningCache,
    LearnedQueryVariant,
    build_query_variants,
)
from .ranker import LocalLearningRanker
from .scan_decision_models import (
    ProviderQualifiedTarget,
    RankedCandidateEvidence,
    ScanDecision,
    ScanDecisionLevel,
    ScanSourceEvidence,
)
from .scan_decision_targets import (
    community_exact_targets,
    exact_links_for,
    provider_qualified_exact_targets,
)

if TYPE_CHECKING:
    from models.metadata_learning import MetadataLearningModelState

    from .evidence_merge import LearningEvidenceMerger
    from .repository import MetadataLearningRepository


class ScanDecisionResolver:
    """Evaluate only a bounded, version-consistent projection of local evidence."""

    _MIN_RANK_SEPARATION = 0.35
    _CACHE_ENTRY_LIMIT = 100_000
    _CACHE_BYTE_LIMIT = 128 * 1024 * 1024

    def __init__(
        self,
        *,
        merger: LearningEvidenceMerger | None = None,
        query_variant_builder: Callable[..., tuple[LearnedQueryVariant, ...]] = (
            build_query_variants
        ),
    ) -> None:
        self._cache = BoundedLearningCache[ScanDecision](
            entry_limit=self._CACHE_ENTRY_LIMIT,
            byte_limit=self._CACHE_BYTE_LIMIT,
        )
        self._variant_cache = BoundedLearningCache[LearnedQueryVariant](
            entry_limit=self._CACHE_ENTRY_LIMIT,
            byte_limit=self._CACHE_BYTE_LIMIT,
        )
        if merger is None:
            from .evidence_merge import LearningEvidenceMerger

            merger = LearningEvidenceMerger()
        self._merger = merger
        self._query_variant_builder = query_variant_builder

    def cache_metrics(self) -> dict[str, dict[str, int]]:
        """Provide cache lifecycle evidence without exposing mutable cache state."""
        return {
            "decisions": self._cache.metrics(),
            "query_variants": self._variant_cache.metrics(),
        }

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
            exact_links = exact_links_for(repository, source)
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
            before.model_version,
            *stable_snapshot.cache_token,
        )
        catalog_versions = tuple(
            dict.fromkeys(
                (
                    *stable_snapshot.community_generations,
                    *stable_snapshot.community_exact_tokens,
                )
            )
        )

        def cache_decision(decision: ScanDecision) -> ScanDecision:
            return self._cache_decision(
                cache_key, replace(decision, catalog_versions=catalog_versions)
            )

        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        variants = self._query_variant_builder(
            platform_id=source.platform_id,
            normalized_lookup_key=source.normalized_lookup_key,
            source_context=source.original_source_context,
            model_version=before.model_version,
            snapshot=stable_snapshot,
            cache=self._variant_cache,
        )

        exact_targets = provider_qualified_exact_targets(exact_links)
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
            return cache_decision(decision)

        # Community provenance can nominate a validated provider fetch only.
        # It never becomes personal learning or a direct ROM assignment.
        community_targets, community_reason = community_exact_targets(
            stable_snapshot.community_exact_references,
            stable_snapshot.community_exact_reason,
        )
        if community_targets:
            return cache_decision(
                ScanDecision(
                    level=ScanDecisionLevel.EXACT,
                    source=source,
                    target=(
                        community_targets[0] if len(community_targets) == 1 else None
                    ),
                    model_version=before.model_version,
                    index_version=before.derived_state_version,
                    bounded_candidate_count=0,
                    ranked_candidates=(),
                    rank_separation=None,
                    reasons=("community_exact_reference",),
                    exact_targets=community_targets,
                    origin="community",
                    reason_code="community_exact_reference",
                ),
            )
        if community_reason is not None:
            return cache_decision(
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
            return cache_decision(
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
        return cache_decision(decision)

    @staticmethod
    def _with_query_variants(
        decision: ScanDecision, variants: tuple[LearnedQueryVariant, ...]
    ) -> ScanDecision:
        return ScanDecision(**{**decision.__dict__, "query_variants": variants})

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
                        evidence_event_ids=tuple(
                            sorted({item.event_id for item in evidence})
                        ),
                    )
                )
            entries.append(max(scored, key=lambda entry: entry.rank))
        return tuple(entries)

    def _cache_decision(
        self, cache_key: tuple[object, ...], decision: ScanDecision
    ) -> ScanDecision:
        self._cache.store(cache_key, decision)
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
