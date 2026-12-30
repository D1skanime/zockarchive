"""Generation-scoped candidates for identity and provider-reference conflicts."""

from datetime import datetime

from sqlalchemy import TIMESTAMP, Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogIdentityConflictBuild(BaseModel):
    """Track a resumable scan of immutable catalog identifiers."""

    __tablename__ = "metadata_catalog_identity_conflict_builds"
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    entry_cursor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    identifier_cursor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CatalogIdentityConflictGroup(BaseModel):
    """A candidate becomes visible when it has distinct conflicting members."""

    __tablename__ = "metadata_catalog_identity_conflict_groups"
    __table_args__ = (
        Index(
            "uq_catalog_identity_conflict_group",
            "generation_id",
            "group_key",
            unique=True,
        ),
        Index(
            "idx_catalog_identity_conflict_page", "generation_id", "is_conflict", "id"
        ),
        Index(
            "idx_catalog_identity_conflict_date",
            "generation_id",
            "is_conflict",
            "detected_at",
            "id",
        ),
        Index(
            "idx_catalog_identity_conflict_risk",
            "generation_id",
            "is_conflict",
            "review_status",
            "detected_at",
            "id",
        ),
    )
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    group_key: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    platform_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    provider_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    catalog_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    member_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_conflict: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    detected_at: Mapped[datetime | None] = mapped_column(
        TIMESTAMP(timezone=True), nullable=True
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    review_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unreviewed"
    )


class CatalogIdentityConflictMember(BaseModel):
    """One distinct catalog identity or provider ID in a candidate group."""

    __tablename__ = "metadata_catalog_identity_conflict_members"
    __table_args__ = (
        Index("idx_catalog_conflict_member_catalog", "group_id", "catalog_id"),
    )
    group_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_identity_conflict_groups.id", ondelete="CASCADE"),
        primary_key=True,
    )
    member_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_value: Mapped[str] = mapped_column(String(255), nullable=False)


class CatalogIdentityConflictDecision(BaseModel):
    """An individual, revision-bound human assessment of a candidate."""

    __tablename__ = "metadata_catalog_identity_conflict_decisions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    group_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_identity_conflict_groups.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    __table_args__ = (
        Index(
            "uq_catalog_identity_decision_revision", "group_id", "revision", unique=True
        ),
    )
