"""Transactional evidence store and reproducible local learner rebuild."""

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from models.metadata_learning import (
    MetadataLearningEvent,
    MetadataLearningEventKind,
    MetadataLearningLink,
    MetadataLearningModelState,
)

from .features import MatchFeatures, normalized_context
from .ranker import LocalLearningRanker, TrainingExample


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


@dataclass(frozen=True)
class ActiveLearningLink:
    """A revocable link together with the ROM that established its evidence."""

    id: int
    event_id: int
    platform_id: int
    source_rom_id: int
    source_context: str
    provider: str
    provider_id: str
    explanation: str


@dataclass(frozen=True)
class ActiveLearningLinksPage:
    """A bounded page of active links and its visibility-safe total."""

    items: list[ActiveLearningLink]
    total: int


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
                MetadataLearningEvent.source_context == context,
                MetadataLearningEvent.is_active.is_(True),
            )
        )
        for prior in prior_events:
            if (prior.target_provider, prior.target_id) != (
                evidence.target_provider,
                evidence.target_id,
            ):
                prior.is_active = False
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
            event_key = sha256(f"{idempotency_key}:{original.id}".encode()).hexdigest()
            existing = session.scalar(
                select(MetadataLearningEvent).where(
                    MetadataLearningEvent.idempotency_key == event_key
                )
            )
            if existing is not None:
                continue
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
            did_retract = True
        if did_retract:
            session.flush()
            self._rebuild(session)

    @begin_session
    def exact_link(
        self,
        *,
        platform_id: int,
        source_context: str,
        session: Session = None,  # type: ignore
    ) -> MetadataLearningLink | None:
        return session.scalar(
            select(MetadataLearningLink).where(
                MetadataLearningLink.platform_id == platform_id,
                MetadataLearningLink.source_context
                == normalized_context(source_context),
                MetadataLearningLink.is_active.is_(True),
            )
        )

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
        """Return a visibility-filtered, bounded operator review page.

        Links retain only an event reference, so this join restores the source
        ROM identity needed for the same per-ROM visibility contract used by
        ROM mutations. Events without a source ROM fail closed.
        """
        statement = (
            select(MetadataLearningLink, MetadataLearningEvent.rom_id)
            .join(
                MetadataLearningEvent,
                MetadataLearningEvent.id == MetadataLearningLink.event_id,
            )
            .where(
                MetadataLearningLink.is_active.is_(True),
                MetadataLearningEvent.rom_id.is_not(None),
            )
        )
        if not is_admin:
            if hidden_platform_ids:
                statement = statement.where(
                    MetadataLearningLink.platform_id.not_in(hidden_platform_ids)
                )
            if hidden_rom_ids:
                statement = statement.where(
                    MetadataLearningEvent.rom_id.not_in(hidden_rom_ids)
                )
        total = session.scalar(select(func.count()).select_from(statement.subquery()))
        rows = session.execute(
            statement.order_by(MetadataLearningLink.id.desc())
            .offset(offset)
            .limit(limit)
        )
        return ActiveLearningLinksPage(
            items=[
                self._active_link(link, source_rom_id) for link, source_rom_id in rows
            ],
            total=total or 0,
        )

    @begin_session
    def active_link(
        self, link_id: int, session: Session = None  # type: ignore
    ) -> ActiveLearningLink | None:
        """Load one active link with its source ROM identity for authorization."""
        row = session.execute(
            select(MetadataLearningLink, MetadataLearningEvent.rom_id)
            .join(
                MetadataLearningEvent,
                MetadataLearningEvent.id == MetadataLearningLink.event_id,
            )
            .where(
                MetadataLearningLink.id == link_id,
                MetadataLearningLink.is_active.is_(True),
                MetadataLearningEvent.rom_id.is_not(None),
            )
        ).one_or_none()
        return self._active_link(*row) if row is not None else None

    @staticmethod
    def _active_link(
        link: MetadataLearningLink, source_rom_id: int
    ) -> ActiveLearningLink:
        return ActiveLearningLink(
            id=link.id,
            event_id=link.event_id,
            platform_id=link.platform_id,
            source_rom_id=source_rom_id,
            source_context=link.source_context,
            provider=link.provider,
            provider_id=link.provider_id,
            explanation=link.explanation,
        )

    @begin_session
    def model_state(
        self, session: Session = None  # type: ignore
    ) -> MetadataLearningModelState | None:
        return session.get(MetadataLearningModelState, self._scope_key)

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
        active_links: dict[tuple[int, str], MetadataLearningEvent] = {}
        for event in active_events:
            active_links[(event.platform_id, event.source_context)] = event
        for event in active_links.values():
            if event.target_provider is None or event.target_id is None:
                continue
            session.add(
                MetadataLearningLink(
                    platform_id=event.platform_id,
                    source_context=event.source_context,
                    provider=event.target_provider,
                    provider_id=event.target_id,
                    event_id=event.id,
                    explanation="aus deiner bestätigten Korrektur gelernt",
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
        for event in events:
            chosen = event.features.get("chosen_features")
            if isinstance(chosen, dict):
                examples.append(TrainingExample(MatchFeatures.from_dict(chosen), True))
            rejected = event.features.get("replaced_features")
            if event.replaced_id is not None and isinstance(rejected, dict):
                examples.append(
                    TrainingExample(MatchFeatures.from_dict(rejected), False)
                )
        return examples
