"""Durable, operator-revocable evidence for local metadata matching learning."""

import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class MetadataLearningEventKind(enum.StrEnum):
    CONFIRM = "confirm"
    RETRACT = "retract"


class MetadataLearningEvent(BaseModel):
    """One successful deliberate metadata decision, never inferred from ROM state."""

    __tablename__ = "metadata_learning_events"
    __table_args__ = (
        Index("uq_metadata_learning_event_key", "idempotency_key", unique=True),
        Index("idx_metadata_learning_event_platform", "platform_id", "is_active"),
        Index("idx_metadata_learning_event_rom_state", "rom_id", "is_active", "kind"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[MetadataLearningEventKind] = mapped_column(
        Enum(MetadataLearningEventKind, native_enum=False), nullable=False
    )
    platform_id: Mapped[int] = mapped_column(
        ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False
    )
    rom_id: Mapped[int | None] = mapped_column(
        ForeignKey("roms.id", ondelete="SET NULL"), nullable=True
    )
    source_name: Mapped[str] = mapped_column(String(700), nullable=False)
    source_context: Mapped[str] = mapped_column(String(700), nullable=False)
    target_provider: Mapped[str | None] = mapped_column(String(64))
    target_id: Mapped[str | None] = mapped_column(String(255))
    replaced_provider: Mapped[str | None] = mapped_column(String(64))
    replaced_id: Mapped[str | None] = mapped_column(String(255))
    candidates: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    features: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    retracted_event_id: Mapped[int | None] = mapped_column(
        ForeignKey("metadata_learning_events.id", ondelete="SET NULL")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class MetadataLearningLink(BaseModel):
    """Materialized active evidence, qualified by its native provider target."""

    __tablename__ = "metadata_learning_links"
    __table_args__ = (
        UniqueConstraint(
            "platform_id",
            "source_context",
            "provider",
            "provider_id",
            name="uq_metadata_learning_link_target",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform_id: Mapped[int] = mapped_column(
        ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False
    )
    source_context: Mapped[str] = mapped_column(String(700), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_id: Mapped[str] = mapped_column(String(255), nullable=False)
    event_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_learning_events.id", ondelete="CASCADE"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)


class MetadataLearningModelState(BaseModel):
    """Recoverable local ranker state rebuilt solely from active event evidence."""

    __tablename__ = "metadata_learning_model_states"

    scope_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    coefficients: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    active_event_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    derived_state_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    trained_at: Mapped[datetime | None] = mapped_column(nullable=True)


class MetadataLearningCandidate(BaseModel):
    """Active provider-qualified evidence used for bounded scan retrieval."""

    __tablename__ = "metadata_learning_candidates"
    __table_args__ = (
        Index(
            "idx_metadata_learning_candidate_target",
            "platform_id",
            "provider",
            "provider_id",
        ),
        Index("idx_metadata_learning_candidate_event", "event_id", unique=True),
        Index(
            "uq_metadata_learning_candidate_target",
            "platform_id",
            "source_context",
            "provider",
            "provider_id",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_learning_events.id", ondelete="CASCADE"), nullable=False
    )
    platform_id: Mapped[int] = mapped_column(
        ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False
    )
    source_context: Mapped[str] = mapped_column(String(700), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_id: Mapped[str] = mapped_column(String(255), nullable=False)
    selected_title: Mapped[str] = mapped_column(String(700), nullable=False)
    selected_features: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class MetadataLearningCandidateToken(BaseModel):
    """Inverted normalized token entry for a platform-local candidate row."""

    __tablename__ = "metadata_learning_candidate_tokens"
    __table_args__ = (
        Index(
            "uq_metadata_learning_candidate_token",
            "candidate_id",
            "token",
            unique=True,
        ),
        Index(
            "idx_metadata_learning_candidate_token_lookup",
            "platform_id",
            "token",
            "candidate_id",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_learning_candidates.id", ondelete="CASCADE"),
        nullable=False,
    )
    platform_id: Mapped[int] = mapped_column(
        ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False
    )
    token: Mapped[str] = mapped_column(String(80), nullable=False)
