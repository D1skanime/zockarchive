"""Immutable download-order ORM records owned by a manifest."""

from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from models.base import BaseModel

if TYPE_CHECKING:
    from models.download_manifest import DownloadManifest, DownloadManifestMember
    from models.download_source_version import DownloadSourceVersion


class DownloadManifestPlanEntryKind(enum.StrEnum):
    """Classify visible original transfers separately from verification records."""

    ARCHIVE_MEMBER = "archive_member"
    ORIGINAL_COMPANION = "original_companion"
    TRANSFER_PART = "transfer_part"
    DIGEST_BLOCK = "digest_block"


class DownloadManifestOrder(BaseModel):
    """One immutable original-file transfer plan for an authorized manifest."""

    __tablename__ = "download_manifest_orders"

    id: Mapped[str] = mapped_column(
        String(length=36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    manifest_id: Mapped[str] = mapped_column(
        ForeignKey("download_manifests.id", ondelete="CASCADE"), unique=True
    )
    revision: Mapped[str] = mapped_column(String(length=64), nullable=False)

    manifest: Mapped[DownloadManifest] = relationship(back_populates="order")
    entries: Mapped[list[DownloadManifestPlanEntry]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="DownloadManifestPlanEntry.ordinal",
    )


class DownloadManifestPlanEntry(BaseModel):
    """One opaque original file, raw part, or internal evidence block in an order."""

    __tablename__ = "download_manifest_plan_entries"
    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "ordinal",
            name="uq_download_manifest_plan_entries_order_ordinal",
        ),
        UniqueConstraint(
            "public_id", name="uq_download_manifest_plan_entries_public_id"
        ),
        CheckConstraint(
            "ordinal >= 0", name="ck_download_manifest_plan_entries_ordinal"
        ),
        CheckConstraint(
            "byte_offset >= 0", name="ck_download_manifest_plan_entries_offset"
        ),
        CheckConstraint(
            "byte_length >= 0", name="ck_download_manifest_plan_entries_length"
        ),
        CheckConstraint(
            "evidence_block_start IS NULL OR evidence_block_start >= 0",
            name="ck_download_manifest_plan_entries_evidence_start",
        ),
        CheckConstraint(
            "evidence_block_end IS NULL OR evidence_block_end >= evidence_block_start",
            name="ck_download_manifest_plan_entries_evidence_end",
        ),
        Index("ix_download_manifest_plan_entries_order_kind", "order_id", "kind"),
        Index("ix_download_manifest_plan_entries_source_version", "source_version_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    public_id: Mapped[str] = mapped_column(
        String(length=36), default=lambda: str(uuid.uuid4()), nullable=False
    )
    order_id: Mapped[str] = mapped_column(
        ForeignKey("download_manifest_orders.id", ondelete="CASCADE"), nullable=False
    )
    manifest_member_id: Mapped[int] = mapped_column(
        ForeignKey("download_manifest_members.id", ondelete="RESTRICT"), nullable=False
    )
    source_version_id: Mapped[str] = mapped_column(
        ForeignKey("download_source_versions.id", ondelete="RESTRICT"), nullable=False
    )
    source_block_digest_id: Mapped[int | None] = mapped_column(
        ForeignKey("download_source_version_block_digests.id", ondelete="RESTRICT"),
        nullable=True,
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[DownloadManifestPlanEntryKind] = mapped_column(
        Enum(
            DownloadManifestPlanEntryKind,
            native_enum=False,
            create_constraint=True,
            length=20,
            name="downloadmanifestplanentrykind",
            values_callable=lambda kinds: [kind.value for kind in kinds],
        ),
        nullable=False,
    )
    destination: Mapped[str] = mapped_column(String(length=700), nullable=False)
    byte_offset: Mapped[int] = mapped_column(BigInteger, nullable=False)
    byte_length: Mapped[int] = mapped_column(BigInteger, nullable=False)
    evidence_sha256: Mapped[str | None] = mapped_column(
        String(length=64), nullable=True
    )
    evidence_block_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evidence_block_end: Mapped[int | None] = mapped_column(Integer, nullable=True)

    order: Mapped[DownloadManifestOrder] = relationship(back_populates="entries")
    member: Mapped[DownloadManifestMember] = relationship(lazy="joined")
    source_version: Mapped[DownloadSourceVersion] = relationship(lazy="joined")

    @validates("evidence_sha256")
    def validate_evidence_sha256(self, _key: str, value: str | None) -> str | None:
        if value is not None and (
            len(value) != 64
            or any(character not in "0123456789abcdef" for character in value)
        ):
            raise ValueError(
                "evidence sha256 must be a lowercase 64-character hexadecimal digest"
            )
        return value
