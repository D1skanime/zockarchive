"""Durable, local-only checkpoints for bounded mapping inventory work."""

from datetime import datetime

from sqlalchemy import (
    TIMESTAMP,
    BigInteger,
    Boolean,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class FolderInventoryQuota(BaseModel):
    """One locked counter bounds inventory rows across all actors and mappings."""

    __tablename__ = "folder_inventory_quota"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    used_rows: Mapped[int] = mapped_column(BigInteger)


class FolderInventoryRun(BaseModel):
    __tablename__ = "folder_inventory_runs"
    __table_args__ = (
        Index(
            "ix_folder_inventory_actor_mapping", "actor_id", "mapping_id", "expires_at"
        ),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    actor_id: Mapped[int] = mapped_column(Integer)
    mapping_id: Mapped[int] = mapped_column(Integer)
    mapping_revision: Mapped[int] = mapped_column(Integer)
    binding_digest: Mapped[str] = mapped_column(String(64))
    scope: Mapped[str] = mapped_column(String(700))
    classifier_version: Mapped[int] = mapped_column(Integer)
    decision_watermark: Mapped[int] = mapped_column(BigInteger, default=0)
    baseline_run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    baseline_generation: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(32))
    generation: Mapped[int] = mapped_column(Integer)
    entry_count: Mapped[int] = mapped_column(BigInteger)
    item_count: Mapped[int] = mapped_column(BigInteger)
    complete: Mapped[bool] = mapped_column(Boolean)
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), index=True)


class FolderInventoryWork(BaseModel):
    __tablename__ = "folder_inventory_work"
    __table_args__ = (
        UniqueConstraint("run_id", "path_digest", name="uq_folder_inventory_run_path"),
        Index("ix_folder_inventory_work_queue", "run_id", "status", "id"),
        Index("ix_folder_inventory_work_parent", "run_id", "parent_digest", "status"),
        Index(
            "ix_folder_inventory_work_choice_pending", "run_id", "choice_pending", "id"
        ),
        Index(
            "ix_folder_inventory_work_fingerprint",
            "run_id",
            "parent_digest",
            "path_digest",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64))
    relative_path: Mapped[str] = mapped_column(String(700))
    path_digest: Mapped[str] = mapped_column(String(64))
    parent_digest: Mapped[str | None] = mapped_column(String(64))
    state: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32))
    cursor: Mapped[int] = mapped_column(BigInteger)
    signature: Mapped[str | None] = mapped_column(Text)
    observed_digest: Mapped[str | None] = mapped_column(String(64))
    subtree_digest: Mapped[str | None] = mapped_column(String(64))
    subtree_entries: Mapped[int | None] = mapped_column(BigInteger)
    classification: Mapped[str | None] = mapped_column(String(32))
    reason: Mapped[str | None] = mapped_column(String(80))
    decision_context: Mapped[str | None] = mapped_column(Text)
    choice_pending: Mapped[bool] = mapped_column(Boolean, default=False)
    installer_count: Mapped[int | None] = mapped_column(BigInteger)
    payload_count: Mapped[int | None] = mapped_column(BigInteger)


class FolderInventoryObservation(BaseModel):
    __tablename__ = "folder_inventory_observations"
    __table_args__ = (
        UniqueConstraint(
            "work_id", "path_digest", name="uq_folder_inventory_observation"
        ),
        Index("ix_folder_inventory_observation_page", "work_id", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    work_id: Mapped[int] = mapped_column(Integer)
    relative_path: Mapped[str] = mapped_column(String(700))
    path_digest: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    evidence: Mapped[str] = mapped_column(Text)
