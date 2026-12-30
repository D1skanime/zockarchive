"""Durable, actor-bound editorial selection and preview snapshots."""

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogEditorialSelection(BaseModel):
    __tablename__ = "metadata_catalog_editorial_selections"
    __table_args__ = (
        Index("idx_catalog_selection_owner", "actor_id", "id"),
        Index("idx_catalog_selection_cleanup", "state", "updated_at", "id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    actor_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    credential_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    projection_version: Mapped[int] = mapped_column(Integer, nullable=False)
    target: Mapped[str] = mapped_column(String(24), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False)
    filters: Mapped[dict] = mapped_column(JSON, nullable=False)
    permission_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    cursor: Mapped[str | None] = mapped_column(Text, nullable=True)
    selected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    excluded_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    failed_stage: Mapped[str | None] = mapped_column(String(24), nullable=True)
    preview_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    package_global_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    package_namespace_revision: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    preview_attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    preview_action: Mapped[str | None] = mapped_column(String(32), nullable=True)
    preview_counts: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class CatalogEditorialSelectionItem(BaseModel):
    __tablename__ = "metadata_catalog_editorial_selection_items"
    __table_args__ = (
        Index("idx_catalog_selection_pending", "selection_id", "state", "source_id"),
    )

    selection_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_editorial_selections.id", ondelete="CASCADE"),
        primary_key=True,
    )
    source_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    expected_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    excluded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    resulting_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    outcome: Mapped[str | None] = mapped_column(String(64), nullable=True)


class CatalogEditorialConflictSelectionItem(BaseModel):
    __tablename__ = "metadata_catalog_editorial_conflict_items"
    __table_args__ = (
        Index(
            "idx_catalog_conflict_selection_pending",
            "selection_id",
            "state",
            "source_key",
        ),
    )

    selection_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_editorial_selections.id", ondelete="CASCADE"),
        primary_key=True,
    )
    source_key: Mapped[str] = mapped_column(String(80), primary_key=True)
    expected_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    excluded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    outcome: Mapped[str | None] = mapped_column(String(64), nullable=True)
