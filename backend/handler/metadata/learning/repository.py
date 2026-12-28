"""Transactional evidence store and reproducible local learner rebuild."""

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
from .evidence_lifecycle import (
    LearningEvidence,
    LearningEvidenceLifecycle,
)
from .evidence_lifecycle import learning_link_reason as learning_link_reason
from .features import normalized_context
from .links import (
    ActiveLearningLink,
    ActiveLearningLinksPage,
    MetadataLearningLinkQueries,
)
from .ranker import LocalLearningRanker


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
                LearningEvidenceLifecycle.record_retraction(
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
        from .review_authority import queue_authority_change

        queue_authority_change(session, event.rom_id)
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
        from .review_authority import queue_authority_change

        queue_authority_change(session, event.rom_id)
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
            did_retract |= LearningEvidenceLifecycle.record_retraction(
                original=original,
                idempotency_key=f"{idempotency_key}:{original.id}",
                actor_id=actor_id,
                session=session,
            )
        if did_retract:
            session.flush()
            self._rebuild(session)
            from .review_authority import queue_authority_change

            for rom_id in {original.rom_id for original in originals}:
                queue_authority_change(session, rom_id)

    @begin_session
    def exact_links(
        self,
        *,
        platform_id: int,
        source_context: str,
        session: Session = None,  # type: ignore
    ) -> tuple[MetadataLearningLink, ...]:
        """Return every active provider-qualified target in stable order.

        A single manual context may deliberately confirm matching metadata from
        several providers. Consumers must keep those targets in their native
        provider namespaces rather than collapsing them into one game identity.
        """
        return tuple(
            session.scalars(
                select(MetadataLearningLink)
                .where(
                    MetadataLearningLink.platform_id == platform_id,
                    MetadataLearningLink.source_context
                    == normalized_context(source_context),
                    MetadataLearningLink.is_active.is_(True),
                )
                .order_by(
                    MetadataLearningLink.provider.asc(),
                    MetadataLearningLink.provider_id.asc(),
                    MetadataLearningLink.id.asc(),
                )
            )
        )

    @begin_session
    def exact_link(
        self,
        *,
        platform_id: int,
        source_context: str,
        session: Session = None,  # type: ignore
    ) -> MetadataLearningLink | None:
        """Return the legacy unqualified target only when it is unambiguous."""
        links = self.exact_links(
            platform_id=platform_id,
            source_context=source_context,
            session=session,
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
        """Keep authority mutations and derived-state replacement transactional.

        No durable job is dispatched here until isolated lifecycle evidence
        proves a revision-bound recovery path that preserves this invariant.
        """
        LearningEvidenceLifecycle.rebuild(session, scope_key=self._scope_key)
