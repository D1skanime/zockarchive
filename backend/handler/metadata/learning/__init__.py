"""Local, conservative metadata-learning building blocks."""

from typing import TYPE_CHECKING

from .candidates import MAX_CANDIDATES, LearningCandidate, LearningCandidateProjection
from .features import (
    MatchFeatures,
    context_anchor_tokens,
    extract_features,
    has_dominating_candidate_evidence,
    has_meaningful_context_overlap,
    normalized_context,
    original_source_context,
)
from .ranker import LearningOutcome, LocalLearningRanker, TrainingExample
from .scan_decision import (
    ProviderQualifiedTarget,
    RankedCandidateEvidence,
    ScanDecision,
    ScanDecisionLevel,
    ScanDecisionResolver,
    ScanSourceEvidence,
)

if TYPE_CHECKING:
    from .evidence_lifecycle import LearningEvidence
    from .repository import MetadataLearningRepository


def __getattr__(name: str) -> object:
    """Delay database-backed exports so pure offline tools need no config."""
    if name in {"LearningEvidence", "MetadataLearningRepository"}:
        from . import repository

        return getattr(repository, name)
    raise AttributeError(name)


__all__ = [
    "LearningEvidence",
    "LearningCandidate",
    "LearningCandidateProjection",
    "LearningOutcome",
    "LocalLearningRanker",
    "MatchFeatures",
    "MAX_CANDIDATES",
    "MetadataLearningRepository",
    "ProviderQualifiedTarget",
    "RankedCandidateEvidence",
    "ScanDecision",
    "ScanDecisionLevel",
    "ScanDecisionResolver",
    "ScanSourceEvidence",
    "TrainingExample",
    "context_anchor_tokens",
    "extract_features",
    "has_dominating_candidate_evidence",
    "has_meaningful_context_overlap",
    "normalized_context",
    "original_source_context",
]
