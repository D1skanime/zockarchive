"""A small, deterministic logistic ranker trained from explicit evidence."""

from dataclasses import dataclass
from math import exp
from typing import Iterable

from .features import MatchFeatures


@dataclass(frozen=True)
class TrainingExample:
    features: MatchFeatures
    label: bool


@dataclass(frozen=True)
class LearningOutcome:
    level: str
    score: float
    reasons: tuple[str, ...]


FEATURE_NAMES = (
    "title_similarity",
    "token_overlap",
    "sequel_agrees",
    "edition_agrees",
    "serial_agrees",
    "region_agrees",
    "language_agrees",
)


class LocalLearningRanker:
    """Local ordering ranker, conservative without independent confirmations.

    Explicit replacements use deterministic logistic fitting. Confirmations of
    previously unknown ROMs can instead form an empirical positive profile,
    provided their feature vectors are genuinely distinct. Scores only order an
    existing provider candidate set and are never calibrated probabilities.

    ``sklearn.linear_model.LogisticRegression`` was considered but is not used:
    this sparse, revocable local evidence needs no heavyweight dependency, and
    logistic output would still require a separate calibration contract.
    """

    version = "local-profile-v4"
    _iterations = 160
    _learning_rate = 0.18
    _regularization = 0.35

    def __init__(
        self, weights: dict[str, float] | None = None, trained: bool = False
    ) -> None:
        self.weights = weights or self._neutral_weights()
        self.trained = trained

    @classmethod
    def _neutral_weights(cls) -> dict[str, float]:
        return {"bias": -2.2, **{name: 0.0 for name in FEATURE_NAMES}}

    @classmethod
    def fit(cls, examples: Iterable[TrainingExample]) -> "LocalLearningRanker":
        """Fit only supplied confirmations and explicit replacement evidence.

        Callers must not manufacture negatives from unselected candidates. A
        positive-only profile learns the observed feature relation, not a
        synthetic rejection. One repeated feature vector remains neutral.
        """
        rows = list(examples)
        if len(rows) < 2:
            return cls()
        labels = {row.label for row in rows}
        if labels == {True}:
            return cls._fit_positive_profile(rows)
        if len(labels) < 2:
            return cls()
        weights = cls._neutral_weights()
        count = float(len(rows))
        for _ in range(cls._iterations):
            gradients = {name: 0.0 for name in weights}
            for row in rows:
                vector = cls._vector(row.features)
                probability = cls._sigmoid(
                    sum(weights[name] * vector[name] for name in weights)
                )
                error = probability - float(row.label)
                for name, value in vector.items():
                    gradients[name] += error * value
            for name in FEATURE_NAMES:
                gradients[name] += cls._regularization * weights[name]
            for name in weights:
                weights[name] -= cls._learning_rate * gradients[name] / count
        return cls(weights, trained=True)

    @classmethod
    def _fit_positive_profile(
        cls, rows: list[TrainingExample]
    ) -> "LocalLearningRanker":
        """Build a one-class feature profile from independently observed matches."""
        vectors = [cls._vector(row.features) for row in rows]
        distinct_vectors = {
            tuple(vector[name] for name in FEATURE_NAMES) for vector in vectors
        }
        if len(vectors) < 2 or len(distinct_vectors) < 2:
            return cls()
        count = float(len(vectors))
        weights = {"bias": 0.0}
        weights.update(
            {
                name: sum(vector[name] for vector in vectors) / count
                for name in FEATURE_NAMES
            }
        )
        return cls(weights, trained=True)

    @staticmethod
    def _sigmoid(value: float) -> float:
        return 1.0 / (1.0 + exp(-max(min(value, 30.0), -30.0)))

    @staticmethod
    def _vector(features: MatchFeatures) -> dict[str, float]:
        return {
            "bias": 1.0,
            "title_similarity": features.title_similarity,
            "token_overlap": features.token_overlap,
            "sequel_agrees": float(features.sequel_agrees),
            "edition_agrees": float(features.edition_agrees),
            "serial_agrees": float(features.serial_agrees),
            "region_agrees": float(features.region_agrees),
            "language_agrees": float(features.language_agrees),
        }

    def raw_score(self, features: MatchFeatures) -> float:
        vector = self._vector(features)
        return sum(self.weights[name] * vector[name] for name in self.weights)

    def score(self, features: MatchFeatures, evidence_count: int) -> LearningOutcome:
        score = self.raw_score(features)
        conflicts: list[str] = []
        if not features.sequel_agrees:
            conflicts.append("conflicting_sequel")
        if not features.edition_agrees:
            conflicts.append("conflicting_edition")
        if not features.serial_agrees:
            conflicts.append("conflicting_serial")
        if not features.region_agrees:
            conflicts.append("conflicting_region")
        if not features.language_agrees:
            conflicts.append("conflicting_language")
        if conflicts:
            return LearningOutcome("open", score, tuple(conflicts))
        if evidence_count == 0:
            return LearningOutcome("open", score, ("no_confirmed_examples",))
        if not self.trained or evidence_count < 2:
            return LearningOutcome("open", score, ("insufficient_confirmed_examples",))
        return LearningOutcome(
            "suggestion",
            score,
            ("independent_confirmed_contexts", "positive_evidence_profile"),
        )
