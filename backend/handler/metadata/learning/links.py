"""Visibility-safe query projection for active learned metadata links."""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.metadata_learning import MetadataLearningEvent, MetadataLearningLink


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


class MetadataLearningLinkQueries:
    """Read active link projections without owning transactions or mutations."""

    @classmethod
    def active_links(
        cls,
        *,
        offset: int,
        limit: int,
        hidden_platform_ids: frozenset[int],
        hidden_rom_ids: frozenset[int],
        is_admin: bool,
        session: Session,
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
            items=[cls._active_link(link, rom_id) for link, rom_id in rows],
            total=total or 0,
        )

    @classmethod
    def active_link(
        cls, link_id: int, *, session: Session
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
        return cls._active_link(*row) if row is not None else None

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
