"""Reusable, server-only integrity evidence for one scanned source version."""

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
    from models.download_manifest import DownloadManifestMember
    from models.rom import RomComponentManifestMember


class DownloadSourceVersionStatus(enum.StrEnum):
    PENDING = "pending"
    PREPARING = "preparing"
    READY = "ready"
    FAILED = "failed"


class DownloadSourceVersion(BaseModel):
    """One immutable scanner-bound source version, independent of user orders.

    The source binding contains only an opaque digest of scanner facts. Paths
    remain at the mapping boundary and are never persisted in this aggregate.
    """

    __tablename__ = "download_source_versions"
    __table_args__ = (
        UniqueConstraint(
            "manifest_member_id",
            "source_binding",
            name="uq_download_source_versions_member_binding",
        ),
        CheckConstraint("size_bytes >= 0", name="ck_download_source_versions_size"),
        CheckConstraint(
            "prepared_bytes >= 0", name="ck_download_source_versions_prepared"
        ),
        CheckConstraint(
            "crc32 IS NULL OR (crc32 >= 0 AND crc32 <= 4294967295)",
            name="ck_download_source_versions_crc32",
        ),
        Index("ix_download_source_versions_status_claim", "status", "claim_token"),
    )

    id: Mapped[str] = mapped_column(
        String(length=36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    manifest_member_id: Mapped[int] = mapped_column(
        ForeignKey("rom_component_manifest_members.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source_binding: Mapped[str] = mapped_column(String(length=64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(length=64), nullable=False)
    content_sha256: Mapped[str | None] = mapped_column(String(length=64), nullable=True)
    crc32: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    mtime_ns: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    device: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    inode: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    immutable_generation: Mapped[str | None] = mapped_column(
        String(length=512), nullable=True
    )
    block_hash_algorithm: Mapped[str | None] = mapped_column(
        String(length=32), nullable=True
    )
    block_hash_revision: Mapped[str | None] = mapped_column(
        String(length=64), nullable=True
    )
    block_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[DownloadSourceVersionStatus] = mapped_column(
        Enum(
            DownloadSourceVersionStatus,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadsourceversionstatus",
            values_callable=lambda values: [value.value for value in values],
        ),
        default=DownloadSourceVersionStatus.PENDING,
        nullable=False,
    )
    prepared_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    failure_reason: Mapped[str | None] = mapped_column(
        String(length=255), nullable=True
    )
    claim_token: Mapped[str | None] = mapped_column(String(length=36), nullable=True)

    manifest_member: Mapped[RomComponentManifestMember] = relationship(
        lazy="joined", back_populates="source_versions"
    )
    block_digests: Mapped[list[DownloadSourceVersionBlockDigest]] = relationship(
        back_populates="source_version",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="DownloadSourceVersionBlockDigest.ordinal",
    )
    manifest_references: Mapped[list[DownloadManifestMember]] = relationship(
        lazy="noload"
    )

    @validates("source_sha256", "content_sha256")
    def validate_sha256(self, _key: str, value: str | None) -> str | None:
        if value is not None and (
            len(value) != 64 or any(char not in "0123456789abcdef" for char in value)
        ):
            raise ValueError(
                "sha256 must be a lowercase 64-character hexadecimal digest"
            )
        return value


class DownloadSourceVersionBlockDigest(BaseModel):
    """One ordered fixed-size digest belonging to reusable source evidence."""

    __tablename__ = "download_source_version_block_digests"
    __table_args__ = (
        UniqueConstraint(
            "source_version_id",
            "ordinal",
            name="uq_download_source_version_blocks_ordinal",
        ),
        CheckConstraint(
            "ordinal >= 0", name="ck_download_source_version_blocks_ordinal"
        ),
        CheckConstraint(
            "byte_length > 0", name="ck_download_source_version_blocks_length"
        ),
        CheckConstraint(
            "length(sha256) = 64 AND sha256 = lower(sha256)",
            name="ck_download_source_version_blocks_sha256",
        ),
        Index(
            "ix_download_source_version_blocks_ordinal", "source_version_id", "ordinal"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_version_id: Mapped[str] = mapped_column(
        ForeignKey("download_source_versions.id", ondelete="CASCADE"), nullable=False
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    byte_length: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(length=64), nullable=False)

    source_version: Mapped[DownloadSourceVersion] = relationship(
        back_populates="block_digests"
    )
