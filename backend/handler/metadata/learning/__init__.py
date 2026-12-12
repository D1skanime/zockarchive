"""Local, conservative metadata-learning building blocks."""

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
from .repository import LearningEvidence, MetadataLearningRepository
from .scan_decision import (
    ProviderQualifiedTarget,
    RankedCandidateEvidence,
    ScanDecision,
    ScanDecisionLevel,
    ScanDecisionResolver,
    ScanSourceEvidence,
)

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
