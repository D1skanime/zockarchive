"""Immutable learning evidence and its derived-state lifecycle."""

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.metadata_learning import (
    MetadataLearningEvent,
    MetadataLearningEventKind,
    MetadataLearningLink,
    MetadataLearningModelState,
)

from .candidates import LearningCandidateProjection
from .features import MatchFeatures
from .ranker import LocalLearningRanker, TrainingExample

LEARNED_FROM_CORRECTION = "learned_from_correction"
LEGACY_LEARNING_LINK_REASONS = {
    "aus deiner bestätigten Korrektur gelernt": LEARNED_FROM_CORRECTION,
}


def learning_link_reason(value: str) -> str:
    """Expose stable codes for materialized links created before reason codes."""
    return LEGACY_LEARNING_LINK_REASONS.get(value, value)


@dataclass(frozen=True)
class LearningEvidence:
    """The immutable snapshot captured after an authorized manual mutation."""

    idempotency_key: str
    platform_id: int
    source_name: str
    source_context: str
    target_provider: str | None
    target_id: str | None
    candidates: dict[str, Any]
    features: dict[str, Any]
    rom_id: int | None = None
    actor_id: int | None = None
    replaced_provider: str | None = None
    replaced_id: str | None = None


class LearningEvidenceLifecycle:
    """Retract labels and rebuild only the state derived from active evidence."""

    @staticmethod
    def record_retraction(
        *,
        original: MetadataLearningEvent,
        idempotency_key: str,
        actor_id: int | None,
        session: Session,
    ) -> bool:
        """Withdraw one provider target without weakening other providers."""
        event_key = sha256(idempotency_key.encode()).hexdigest()
        existing = session.scalar(
            select(MetadataLearningEvent).where(
                MetadataLearningEvent.idempotency_key == event_key
            )
        )
        if existing is not None:
            return False
        original.is_active = False
        session.add(
            MetadataLearningEvent(
                idempotency_key=event_key,
                kind=MetadataLearningEventKind.RETRACT,
                platform_id=original.platform_id,
                rom_id=original.rom_id,
                source_name=original.source_name,
                source_context=original.source_context,
                target_provider=original.target_provider,
                target_id=original.target_id,
                replaced_provider=original.replaced_provider,
                replaced_id=original.replaced_id,
                candidates=original.candidates,
                features=original.features,
                actor_id=actor_id,
                model_version=LocalLearningRanker.version,
                retracted_event_id=original.id,
            )
        )
        return True

    @classmethod
    def rebuild(cls, session: Session, *, scope_key: str) -> None:
        """Atomically replace derived state before advancing its authority version.

        Callers invoke this in the same transaction as a confirmation or
        retraction. A scan can therefore observe the old complete projection,
        the new complete projection, or fail open when its version changes,
        but it cannot use a committed authority mutation with stale links.
        """
        active_events = list(
            session.scalars(
                select(MetadataLearningEvent)
                .where(
                    MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
                    MetadataLearningEvent.is_active.is_(True),
                )
                .order_by(MetadataLearningEvent.id)
            )
        )
        session.query(MetadataLearningLink).delete(synchronize_session=False)
        LearningCandidateProjection.rebuild(session, active_events)
        active_links: dict[tuple[int, str, str, str], MetadataLearningEvent] = {}
        for event in active_events:
            if event.target_provider is None or event.target_id is None:
                continue
            active_links[
                (
                    event.platform_id,
                    event.source_context,
                    event.target_provider,
                    event.target_id,
                )
            ] = event
        for event in active_links.values():
            session.add(
                MetadataLearningLink(
                    platform_id=event.platform_id,
                    source_context=event.source_context,
                    provider=event.target_provider,
                    provider_id=event.target_id,
                    event_id=event.id,
                    explanation=LEARNED_FROM_CORRECTION,
                )
            )
        ranker = LocalLearningRanker.fit(cls.training_examples(active_events))
        state = session.get(MetadataLearningModelState, scope_key)
        if state is None:
            state = MetadataLearningModelState(scope_key=scope_key)
            session.add(state)
        state.model_version = ranker.version
        state.coefficients = ranker.weights
        state.active_event_count = len(active_events)
        # Advance only after every derived projection has been replaced. The
        # resolver uses this token to reject a concurrent mixed observation.
        state.derived_state_version = (state.derived_state_version or 0) + 1
        state.trained_at = datetime.now(timezone.utc) if ranker.trained else None
        session.flush()

    @staticmethod
    def training_examples(
        events: list[MetadataLearningEvent],
    ) -> list[TrainingExample]:
        """Use deliberate labels, never an unchosen candidate as a negative label."""
        examples: list[TrainingExample] = []
        seen_targets: set[tuple[int, str, str | None, str | None]] = set()
        for event in events:
            semantic_key = (
                event.platform_id,
                event.source_context,
                event.target_provider,
                event.target_id,
            )
            if semantic_key in seen_targets:
                continue
            seen_targets.add(semantic_key)
            chosen = event.features.get("chosen_features")
            if isinstance(chosen, dict):
                examples.append(TrainingExample(MatchFeatures.from_dict(chosen), True))
            rejected = event.features.get("replaced_features")
            if event.replaced_id is not None and isinstance(rejected, dict):
                examples.append(
                    TrainingExample(MatchFeatures.from_dict(rejected), False)
                )
        return examples
