"""Durable review projections separate from authoritative learning evidence."""

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel, utc_now


class IntelligenceReviewGeneration(BaseModel):
    """Monotonic revision for detecting changes to filtered selections."""

    __tablename__ = "intelligence_review_generation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unrecoverable_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    authority_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    authority_cursor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    authority_complete: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )


class IntelligenceReviewCase(BaseModel):
    """One mapped game identity; repeated scan observations do not merge games."""

    __tablename__ = "intelligence_review_cases"
    __table_args__ = (
        UniqueConstraint("mapping_id", "rom_id", name="uq_review_case_game"),
        Index("ix_review_case_platform_status", "platform_id", "status", "id"),
        Index("ix_review_case_updated", "last_observed_at", "id"),
        Index("ix_review_case_model", "model_version", "id"),
        Index("ix_review_case_priority", "priority", "last_observed_at", "id"),
        Index("ix_review_case_rom", "rom_id", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mapping_id: Mapped[int] = mapped_column(
        ForeignKey("platform_storage_mappings.id", ondelete="CASCADE"), nullable=False
    )
    rom_id: Mapped[int] = mapped_column(
        ForeignKey("roms.id", ondelete="CASCADE"), nullable=False
    )
    platform_id: Mapped[int] = mapped_column(
        ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    problem_group: Mapped[str] = mapped_column(
        String(64), nullable=False, default="unavailable"
    )
    evidence_complete: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    candidate_state: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unavailable"
    )
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reserved_by_selection: Mapped[str | None] = mapped_column(String(36))
    model_version: Mapped[str | None] = mapped_column(String(64))
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    last_outbox_id: Mapped[int] = mapped_column(Integer, nullable=False)
    decision: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class IntelligenceReviewObservation(BaseModel):
    """One idempotent scan observation, never an independent training label."""

    __tablename__ = "intelligence_review_observations"
    __table_args__ = (
        UniqueConstraint(
            "operation_id",
            "attempt_id",
            "case_id",
            "facts_digest",
            name="uq_review_observation_scan",
        ),
        Index("ix_review_observation_case_time", "case_id", "observed_at", "id"),
        Index("ix_review_observation_compaction", "compacted", "observed_at", "id"),
        Index(
            "ix_review_observation_model_time",
            "model_version",
            "observed_at",
            "case_id",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"), nullable=False
    )
    operation_id: Mapped[str] = mapped_column(String(36), nullable=False)
    attempt_id: Mapped[str] = mapped_column(String(36), nullable=False)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    facts_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(64))
    facts: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    compacted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class IntelligenceReviewOutbox(BaseModel):
    """Bounded scan facts awaiting independent, retryable projection."""

    __tablename__ = "intelligence_review_outbox"
    __table_args__ = (Index("ix_review_outbox_pending", "processed", "id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    operation_id: Mapped[str] = mapped_column(String(36), nullable=False)
    attempt_id: Mapped[str] = mapped_column(String(36), nullable=False)
    mapping_id: Mapped[int] = mapped_column(Integer, nullable=False)
    rom_id: Mapped[int] = mapped_column(Integer, nullable=False)
    facts: Mapped[dict] = mapped_column(JSON, nullable=False)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    processed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    failure_code: Mapped[str | None] = mapped_column(String(64))


class IntelligenceReviewRecovery(BaseModel):
    """Acknowledged diagnostic enqueue failures without locking scan rows."""

    __tablename__ = "intelligence_review_recovery"
    scan_item_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    failure_version: Mapped[int] = mapped_column(Integer, nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)


class IntelligenceReviewObservationDay(BaseModel):
    """Daily aggregate of scan evaluations, independent of training evidence."""

    __tablename__ = "intelligence_review_observation_days"
    __table_args__ = (
        UniqueConstraint(
            "case_id",
            "observed_day",
            "model_version",
            "group_digest",
            name="uq_review_observation_day",
        ),
        Index("ix_review_day_time_model", "observed_day", "model_version", "case_id"),
        Index("ix_review_day_case_time", "case_id", "observed_day", "model_version"),
        Index("ix_review_day_model_time", "model_version", "observed_day", "case_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"), nullable=False
    )
    observed_day: Mapped[date] = mapped_column(Date, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    group_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    group_facts: Mapped[dict] = mapped_column(JSON, nullable=False)
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class IntelligenceReviewCaseEvidence(BaseModel):
    """References needed to enforce visibility of current candidate evidence."""

    __tablename__ = "intelligence_review_case_evidence"
    __table_args__ = (
        UniqueConstraint("case_id", "event_id", name="uq_review_case_evidence"),
        Index("ix_review_case_evidence_event", "event_id", "case_id"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"), nullable=False
    )
    event_id: Mapped[int] = mapped_column(Integer, nullable=False)
