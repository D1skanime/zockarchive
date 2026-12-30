"""Local structural decisions and their immutable operator history."""

from sqlalchemy import BigInteger, Boolean, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class ScanFolderDecision(BaseModel):
    __tablename__ = "scan_folder_decisions"
    __table_args__ = (
        UniqueConstraint(
            "mapping_id",
            "binding_digest",
            "path_digest",
            name="uq_scan_folder_binding_path",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    mapping_id: Mapped[int] = mapped_column(Integer)
    storage_root_id: Mapped[int] = mapped_column(Integer)
    mapping_relative_path: Mapped[str] = mapped_column(String(700))
    binding_digest: Mapped[str] = mapped_column(String(64))
    relative_path: Mapped[str] = mapped_column(String(700))
    path_digest: Mapped[str] = mapped_column(String(64))
    classifier_version: Mapped[int] = mapped_column(Integer)
    structure_digest: Mapped[str] = mapped_column(String(64))
    entry_count: Mapped[int] = mapped_column(Integer)
    decision: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[int] = mapped_column(Integer)
    provenance: Mapped[str] = mapped_column(String(32))
    listing_digest: Mapped[str | None] = mapped_column(String(64))
    listing_count: Mapped[int | None] = mapped_column(BigInteger)
    pending_tree: Mapped[bool] = mapped_column(Boolean, default=False)


class ScanFolderDecisionEvent(BaseModel):
    __tablename__ = "scan_folder_decision_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    decision_id: Mapped[int] = mapped_column(Integer, index=True)
    decision: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[int] = mapped_column(Integer)
    provenance: Mapped[str] = mapped_column(String(32))
    classifier_version: Mapped[int] = mapped_column(Integer)
    structure_digest: Mapped[str] = mapped_column(String(64))
    entry_count: Mapped[int] = mapped_column(Integer)
