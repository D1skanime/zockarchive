"""Bounded reads and deterministic rebuilds for active learning candidates."""

from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from models.metadata_learning import (
    MetadataLearningCandidate,
    MetadataLearningCandidateToken,
    MetadataLearningEvent,
)

from .features import MatchFeatures, context_anchor_tokens

MAX_CANDIDATES = 24
TOKEN_LENGTH = 80


@dataclass(frozen=True)
class LearningCandidate:
    """Provider-qualified evidence returned to a later scan decision."""

    event_id: int
    platform_id: int
    source_context: str
    provider: str
    provider_id: str
    selected_title: str
    selected_features: MatchFeatures


class LearningCandidateProjection:
    """Materialize and query only active explicit manual confirmation evidence."""

    @staticmethod
    def rebuild(session: Session, events: list[MetadataLearningEvent]) -> None:
        """Replace the derived projection inside the caller's transaction."""
        session.execute(delete(MetadataLearningCandidateToken))
        session.execute(delete(MetadataLearningCandidate))
        seen_targets: set[tuple[int, str, str, str]] = set()
        for event in events:
            candidate = LearningCandidateProjection._from_event(event)
            if candidate is None:
                continue
            target_key = (
                candidate.platform_id,
                candidate.source_context,
                candidate.provider,
                candidate.provider_id,
            )
            # Duplicate imports and repeated files are one observation.  The
            # projection retains the first event only, so row count never
            # becomes evidence of independent operator decisions.
            if target_key in seen_targets:
                continue
            seen_targets.add(target_key)
            session.add(candidate)
            session.flush()
            session.add_all(
                MetadataLearningCandidateToken(
                    candidate_id=candidate.id,
                    platform_id=candidate.platform_id,
                    token=token,
                )
                for token in LearningCandidateProjection._tokens(
                    f"{candidate.source_context} {candidate.selected_title}"
                )
            )

    @staticmethod
    def query(
        session: Session,
        *,
        platform_id: int,
        source_context: str,
        limit: int = MAX_CANDIDATES,
    ) -> tuple[LearningCandidate, ...]:
        """Return a deterministic, platform-local and token-first candidate page."""
        if limit < 1 or limit > MAX_CANDIDATES:
            raise ValueError(f"candidate limit must be between 1 and {MAX_CANDIDATES}")
        tokens = LearningCandidateProjection._tokens(source_context)
        if not tokens:
            return ()
        matches = (
            select(
                MetadataLearningCandidate, func.count(MetadataLearningCandidateToken.id)
            )
            .join(
                MetadataLearningCandidateToken,
                MetadataLearningCandidateToken.candidate_id
                == MetadataLearningCandidate.id,
            )
            .where(
                MetadataLearningCandidate.platform_id == platform_id,
                MetadataLearningCandidateToken.platform_id == platform_id,
                MetadataLearningCandidateToken.token.in_(tokens),
            )
            .group_by(MetadataLearningCandidate.id)
            .order_by(
                func.count(MetadataLearningCandidateToken.id).desc(),
                MetadataLearningCandidate.event_id.desc(),
                MetadataLearningCandidate.id.desc(),
            )
            .limit(limit)
        )
        return tuple(
            LearningCandidate(
                event_id=candidate.event_id,
                platform_id=candidate.platform_id,
                source_context=candidate.source_context,
                provider=candidate.provider,
                provider_id=candidate.provider_id,
                selected_title=candidate.selected_title,
                selected_features=MatchFeatures.from_dict(candidate.selected_features),
            )
            for candidate, _ in session.execute(matches)
        )

    @staticmethod
    def _from_event(event: MetadataLearningEvent) -> MetadataLearningCandidate | None:
        title = event.features.get("selected_title")
        selected_features = event.features.get("chosen_features")
        if (
            event.target_provider is None
            or event.target_id is None
            or not isinstance(title, str)
            or not title.strip()
            or not isinstance(selected_features, dict)
        ):
            return None
        return MetadataLearningCandidate(
            event_id=event.id,
            platform_id=event.platform_id,
            source_context=event.source_context,
            provider=event.target_provider,
            provider_id=event.target_id,
            selected_title=title.strip()[:700],
            selected_features=selected_features,
        )

    @staticmethod
    def _tokens(value: str) -> tuple[str, ...]:
        """Index only identity-bearing source and target terms for comparison."""
        return tuple(
            sorted({token[:TOKEN_LENGTH] for token in context_anchor_tokens(value)})
        )
