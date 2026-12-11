"""Local, conservative metadata-learning building blocks."""

from .candidates import MAX_CANDIDATES, LearningCandidate, LearningCandidateProjection
from .features import (
    MatchFeatures,
    extract_features,
    has_dominating_candidate_evidence,
    normalized_context,
    original_source_context,
)
from .ranker import LearningOutcome, LocalLearningRanker, TrainingExample
from .repository import LearningEvidence, MetadataLearningRepository

__all__ = [
    "LearningEvidence",
    "LearningCandidate",
    "LearningCandidateProjection",
    "LearningOutcome",
    "LocalLearningRanker",
    "MatchFeatures",
    "MAX_CANDIDATES",
    "MetadataLearningRepository",
    "TrainingExample",
    "extract_features",
    "has_dominating_candidate_evidence",
    "normalized_context",
    "original_source_context",
]
