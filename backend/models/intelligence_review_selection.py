"""Persistent, revision-bound review selections and reservation results."""

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class IntelligenceReviewSelection(BaseModel):
    __tablename__ = "intelligence_review_selections"
    __table_args__ = (Index("ix_review_selection_owner", "actor_id", "id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    actor_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    filters: Mapped[dict] = mapped_column(JSON, nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="filtered")
    permission_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    generation_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    authority_version: Mapped[int] = mapped_column(Integer, nullable=False)
    outbox_watermark: Mapped[int] = mapped_column(Integer, nullable=False)
    cursor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    previewed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="building")
    selected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conflict_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64))


class IntelligenceReviewSelectionItem(BaseModel):
    __tablename__ = "intelligence_review_selection_items"
    __table_args__ = (
        Index("ix_review_selection_item_pending", "selection_id", "state", "case_id"),
    )

    selection_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_review_selections.id", ondelete="CASCADE"),
        primary_key=True,
    )
    case_id: Mapped[int] = mapped_column(
        ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"),
        primary_key=True,
    )
    expected_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    resulting_revision: Mapped[int | None] = mapped_column(Integer)
    excluded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
