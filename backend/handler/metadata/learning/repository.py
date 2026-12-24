"""Transactional evidence store and reproducible local learner rebuild."""

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.metadata_learning import (
    MetadataLearningEvent,
    MetadataLearningEventKind,
    MetadataLearningLink,
    MetadataLearningModelState,
)

from .candidates import LearningCandidate, LearningCandidateProjection
from .features import MatchFeatures, normalized_context
from .links import (
    ActiveLearningLink,
    ActiveLearningLinksPage,
    MetadataLearningLinkQueries,
)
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


class MetadataLearningRepository:
    """Store explicit labels only, and rebuild all derived learning state.

    The application calls this after a successful manual transaction. This
    handler deliberately has no provider or scan dependency, so a rebuild can
    neither fetch data nor overwrite an existing metadata assignment.
    """

    _scope_key = "global"

    @begin_session
    def record_confirmation(
        self, evidence: LearningEvidence, session: Session = None  # type: ignore
    ) -> MetadataLearningEvent:
        existing = session.scalar(
            select(MetadataLearningEvent).where(
                MetadataLearningEvent.idempotency_key == evidence.idempotency_key
            )
        )
        if existing is not None:
            return existing
        context = normalized_context(evidence.source_context)
        duplicate = session.scalar(
            select(MetadataLearningEvent)
            .where(
                MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
                MetadataLearningEvent.platform_id == evidence.platform_id,
                MetadataLearningEvent.rom_id == evidence.rom_id,
                MetadataLearningEvent.source_context == context,
                MetadataLearningEvent.target_provider == evidence.target_provider,
                MetadataLearningEvent.target_id == evidence.target_id,
                MetadataLearningEvent.is_active.is_(True),
            )
            .order_by(MetadataLearningEvent.id.desc())
        )
        if duplicate is not None:
            return duplicate
        prior_events = session.scalars(
            select(MetadataLearningEvent).where(
                MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
                MetadataLearningEvent.platform_id == evidence.platform_id,
                MetadataLearningEvent.rom_id == evidence.rom_id,
                MetadataLearningEvent.source_context == context,
                MetadataLearningEvent.target_provider == evidence.target_provider,
                MetadataLearningEvent.is_active.is_(True),
            )
        )
        for prior in prior_events:
            if prior.target_id != evidence.target_id:
                self._record_retraction(
                    original=prior,
                    idempotency_key=f"{evidence.idempotency_key}:replace:{prior.id}",
                    actor_id=evidence.actor_id,
                    session=session,
                )
        event = MetadataLearningEvent(
            idempotency_key=evidence.idempotency_key[:64],
            kind=MetadataLearningEventKind.CONFIRM,
            platform_id=evidence.platform_id,
            rom_id=evidence.rom_id,
            source_name=evidence.source_name[:700],
            source_context=context,
            target_provider=evidence.target_provider,
            target_id=evidence.target_id,
            replaced_provider=evidence.replaced_provider,
            replaced_id=evidence.replaced_id,
            candidates=evidence.candidates,
            features=evidence.features,
            actor_id=evidence.actor_id,
            model_version=LocalLearningRanker.version,
        )
        session.add(event)
        session.flush()
        self._rebuild(session)
        return event

    @begin_session
    def retract(
        self,
        *,
        idempotency_key: str,
        event_id: int,
        actor_id: int | None,
        session: Session = None,  # type: ignore
    ) -> MetadataLearningEvent | None:
        """Deactivate an explicit rule and rebuild without its contribution."""
        existing = session.scalar(
            select(MetadataLearningEvent).where(
                MetadataLearningEvent.idempotency_key == idempotency_key
            )
        )
        if existing is not None:
            return existing
        original = session.get(MetadataLearningEvent, event_id)
        if original is None or original.kind != MetadataLearningEventKind.CONFIRM:
            return None
        original.is_active = False
        event = MetadataLearningEvent(
            idempotency_key=idempotency_key[:64],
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
        session.add(event)
        session.flush()
        self._rebuild(session)
        return event

    @begin_session
    def retract_context(
        self,
        *,
        platform_id: int,
        rom_id: int,
        source_context: str,
        idempotency_key: str,
        session: Session = None,  # type: ignore
    ) -> None:
        """Retract every active confirmation for an explicit ROM unmatch."""
        originals = list(
            session.scalars(
                select(MetadataLearningEvent)
                .where(
                    MetadataLearningEvent.platform_id == platform_id,
                    MetadataLearningEvent.rom_id == rom_id,
                    MetadataLearningEvent.source_context
                    == normalized_context(source_context),
                    MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
                    MetadataLearningEvent.is_active.is_(True),
                )
                .order_by(MetadataLearningEvent.id.desc())
            )
        )
        self._retract_confirmations(
            originals=originals,
            idempotency_key=idempotency_key,
            actor_id=None,
            session=session,
        )

    @begin_session
    def retract_link(
        self,
        *,
        event_id: int,
        idempotency_key: str,
        actor_id: int | None,
        session: Session = None,  # type: ignore
    ) -> None:
        """Revoke every duplicate confirmation that carries one visible link."""
        original = session.get(MetadataLearningEvent, event_id)
        if original is None or original.kind != MetadataLearningEventKind.CONFIRM:
            return
        if original.rom_id is None:
            originals = [original] if original.is_active else []
        else:
            originals = list(
                session.scalars(
                    select(MetadataLearningEvent)
                    .where(
                        MetadataLearningEvent.platform_id == original.platform_id,
                        MetadataLearningEvent.rom_id == original.rom_id,
                        MetadataLearningEvent.source_context == original.source_context,
                        MetadataLearningEvent.target_provider
                        == original.target_provider,
                        MetadataLearningEvent.target_id == original.target_id,
                        MetadataLearningEvent.kind == MetadataLearningEventKind.CONFIRM,
                        MetadataLearningEvent.is_active.is_(True),
                    )
                    .order_by(MetadataLearningEvent.id.desc())
                )
            )
        self._retract_confirmations(
            originals=originals,
            idempotency_key=idempotency_key,
            actor_id=actor_id,
            session=session,
        )

    def _retract_confirmations(
        self,
        *,
        originals: list[MetadataLearningEvent],
        idempotency_key: str,
        actor_id: int | None,
        session: Session,
    ) -> None:
        """Deactivate a bounded evidence group and rebuild it exactly once."""
        did_retract = False
        for original in originals:
            did_retract |= self._record_retraction(
                original=original,
                idempotency_key=f"{idempotency_key}:{original.id}",
                actor_id=actor_id,
                session=session,
            )
        if did_retract:
            session.flush()
            self._rebuild(session)

    @staticmethod
    def _record_retraction(
        *,
        original: MetadataLearningEvent,
        idempotency_key: str,
        actor_id: int | None,
        session: Session,
    ) -> bool:
        """Withdraw one provider target without weakening other providers.

        A correction only invalidates the selected provider relation.  Whole-ROM
        unmatch calls this helper for every active relation explicitly.
        """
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

    @begin_session
    def exact_link(
        self,
        *,
        platform_id: int,
        source_context: str,
        session: Session = None,  # type: ignore
    ) -> MetadataLearningLink | None:
        links = list(
            session.scalars(
                select(MetadataLearningLink).where(
                    MetadataLearningLink.platform_id == platform_id,
                    MetadataLearningLink.source_context
                    == normalized_context(source_context),
                    MetadataLearningLink.is_active.is_(True),
                )
            )
        )
        # A shared context can deliberately retain IGDB, ScreenScraper and
        # LaunchBox links.  Existing exact-decision callers can consume one
        # target only, so ambiguity fails open instead of discarding evidence.
        return links[0] if len(links) == 1 else None

    @begin_session
    def active_links(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        hidden_platform_ids: frozenset[int] = frozenset(),
        hidden_rom_ids: frozenset[int] = frozenset(),
        is_admin: bool = False,
        session: Session = None,  # type: ignore
    ) -> ActiveLearningLinksPage:
        return MetadataLearningLinkQueries.active_links(
            offset=offset,
            limit=limit,
            hidden_platform_ids=hidden_platform_ids,
            hidden_rom_ids=hidden_rom_ids,
            is_admin=is_admin,
            session=session,
        )

    @begin_session
    def active_link(
        self, link_id: int, session: Session = None  # type: ignore
    ) -> ActiveLearningLink | None:
        return MetadataLearningLinkQueries.active_link(link_id, session=session)

    @begin_session
    def model_state(
        self, session: Session = None  # type: ignore
    ) -> MetadataLearningModelState | None:
        return session.get(MetadataLearningModelState, self._scope_key)

    @begin_session
    def ensure_current_state(
        self,
        session: Session = None,  # type: ignore
    ) -> MetadataLearningModelState:
        """Rebuild only derived state when the local learner version changes."""
        state = session.get(MetadataLearningModelState, self._scope_key)
        if state is None or state.model_version != LocalLearningRanker.version:
            self._rebuild(session)
            state = session.get(MetadataLearningModelState, self._scope_key)
        assert state is not None
        return state

    @begin_session
    def candidates(
        self,
        *,
        platform_id: int,
        source_context: str,
        limit: int,
        session: Session = None,  # type: ignore
    ) -> tuple[LearningCandidate, ...]:
        """Read a bounded projection page without scheduling a rebuild."""
        return LearningCandidateProjection.query(
            session,
            platform_id=platform_id,
            source_context=source_context,
            limit=limit,
        )

    def _rebuild(self, session: Session) -> None:
        """Rebuild materialized links and coefficients from active confirmations."""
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
        examples = self._training_examples(active_events)
        ranker = LocalLearningRanker.fit(examples)
        state = session.get(MetadataLearningModelState, self._scope_key)
        if state is None:
            state = MetadataLearningModelState(scope_key=self._scope_key)
            session.add(state)
        state.model_version = ranker.version
        state.coefficients = ranker.weights
        state.active_event_count = len(active_events)
        state.derived_state_version = (state.derived_state_version or 0) + 1
        state.trained_at = datetime.now(timezone.utc) if ranker.trained else None
        session.flush()

    @staticmethod
    def _training_examples(
        events: list[MetadataLearningEvent],
    ) -> list[TrainingExample]:
        """Read only labels deliberately persisted by the manual flow.

        A candidate snapshot alone is not a negative label. The manual flow can
        persist an explicit ``replaced_features`` negative when the operator
        replaces a known earlier assignment.
        """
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
