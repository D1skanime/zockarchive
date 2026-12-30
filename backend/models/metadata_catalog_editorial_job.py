"""Auditable, revision-guarded community editorial jobs and tasks."""

from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogEditorialJob(BaseModel):
    __tablename__ = "metadata_catalog_editorial_jobs"
    __table_args__ = (
        Index("uq_catalog_job_preview", "selection_id", "preview_attempt", unique=True),
        Index("idx_catalog_job_actor", "actor_id", "id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    selection_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_editorial_selections.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    selection_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    preview_attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    cursor_id: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cursor_key: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    lease_token: Mapped[str | None] = mapped_column(String(36), nullable=True)
    total_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    validation_processed: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    applied_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    conflict_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    excluded_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    undo_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    undo_conflicts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    failed_stage: Mapped[str | None] = mapped_column(String(24), nullable=True)


class CatalogEditorialTask(BaseModel):
    __tablename__ = "metadata_catalog_editorial_tasks"
    __table_args__ = (
        Index("uq_catalog_task_job_source", "job_id", "source_key", unique=True),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    job_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_editorial_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_key: Mapped[str] = mapped_column(String(80), nullable=False)
    source_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    generation_id: Mapped[int] = mapped_column(Integer, nullable=False)
    target: Mapped[str] = mapped_column(String(24), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    locale: Mapped[str | None] = mapped_column(String(35), nullable=True)
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class CatalogEditorialJobResult(BaseModel):
    __tablename__ = "metadata_catalog_editorial_job_results"

    job_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_editorial_jobs.id", ondelete="CASCADE"),
        primary_key=True,
    )
    source_key: Mapped[str] = mapped_column(String(80), primary_key=True)
    source_label: Mapped[str] = mapped_column(String(160), nullable=False)
    expected_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    task_id: Mapped[str | None] = mapped_column(
        ForeignKey("metadata_catalog_editorial_tasks.id", ondelete="SET NULL"),
        nullable=True,
    )
    task_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    undo_outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)


class CatalogEditorialJobEvent(BaseModel):
    __tablename__ = "metadata_catalog_editorial_job_events"
    __table_args__ = (Index("idx_catalog_job_events", "job_id", "id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_editorial_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False)
