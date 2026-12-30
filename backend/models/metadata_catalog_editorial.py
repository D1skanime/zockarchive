"""Revisioned editorial review history for private catalog contributions."""

from datetime import datetime

from sqlalchemy import TIMESTAMP, Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel
from utils.database import CustomJSON


class CatalogCurationEvent(BaseModel):
    """A field revision and its preceding value, retained for guarded reversal."""

    __tablename__ = "metadata_catalog_curation_events"
    __table_args__ = (
        Index(
            "uq_catalog_curation_event_revision", "field_id", "revision", unique=True
        ),
        Index("idx_catalog_curation_event_history", "namespace", "catalog_id", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    field_id: Mapped[int | None] = mapped_column(
        ForeignKey("metadata_catalog_curation_fields.id", ondelete="SET NULL"),
        nullable=True,
    )
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    field_name: Mapped[str] = mapped_column(String(64), nullable=False)
    locale: Mapped[str] = mapped_column(String(35), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(24), nullable=False)
    previous_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    previous_provenance: Mapped[dict | None] = mapped_column(
        CustomJSON(), nullable=True
    )
    previous_rights_confirmed: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    previous_public_context_confirmed: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    previous_review_status: Mapped[str | None] = mapped_column(
        String(24), nullable=True
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class CatalogContributionConflict(BaseModel):
    """A human-confirmed conflict against one recorded catalog generation."""

    __tablename__ = "metadata_catalog_contribution_conflicts"
    __table_args__ = (
        Index(
            "idx_catalog_contribution_conflict_date",
            "active",
            "detected_at",
            "field_id",
        ),
        Index(
            "idx_catalog_contribution_conflict_risk",
            "active",
            "base_generation_id",
            "detected_at",
            "field_id",
        ),
    )

    field_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_curation_fields.id", ondelete="CASCADE"),
        primary_key=True,
    )
    base_generation_id: Mapped[int | None] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="SET NULL"),
        nullable=True,
    )
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False
    )
