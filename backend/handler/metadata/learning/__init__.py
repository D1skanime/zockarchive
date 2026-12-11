"""Local, conservative metadata-learning building blocks."""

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
    "LearningOutcome",
    "LocalLearningRanker",
    "MatchFeatures",
    "MetadataLearningRepository",
    "TrainingExample",
    "extract_features",
    "has_dominating_candidate_evidence",
    "normalized_context",
    "original_source_context",
]
