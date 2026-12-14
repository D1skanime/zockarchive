from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from models.base import BaseModel

if TYPE_CHECKING:
    from models.download_source_version import DownloadSourceVersion
    from models.rom import Rom, RomComponent, RomComponentManifestMember
    from models.user import User


class DownloadManifestStatus(enum.StrEnum):
    VALID = "valid"
    EXPIRED = "expired"
    REVOKED = "revoked"
    SOURCE_CHANGED = "source_changed"


class DownloadManifestPlanEntryKind(enum.StrEnum):
    """Classify visible original transfers separately from verification records."""

    ARCHIVE_MEMBER = "archive_member"
    ORIGINAL_COMPANION = "original_companion"
    TRANSFER_PART = "transfer_part"
    DIGEST_BLOCK = "digest_block"


class DownloadManifest(BaseModel):
    __tablename__ = "download_manifests"
    __table_args__ = (
        CheckConstraint(
            "archive_member_count IS NULL OR archive_member_count > 0",
            name="ck_download_manifests_archive_member_count",
        ),
        CheckConstraint(
            "archive_total_size_bytes IS NULL OR archive_total_size_bytes >= 0",
            name="ck_download_manifests_archive_total_size",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(length=36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(nullable=False)
    status: Mapped[DownloadManifestStatus] = mapped_column(
        Enum(
            DownloadManifestStatus,
            native_enum=False,
            create_constraint=True,
            length=20,
            name="downloadmanifeststatus",
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        default=DownloadManifestStatus.VALID,
        nullable=False,
    )
    archive_format_revision: Mapped[str | None] = mapped_column(
        String(length=64), nullable=True
    )
    archive_etag: Mapped[str | None] = mapped_column(String(length=64), nullable=True)
    archive_member_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    archive_total_size_bytes: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True
    )
    archive_generation_binding: Mapped[str | None] = mapped_column(
        String(length=64), nullable=True
    )
    block_hash_algorithm: Mapped[str | None] = mapped_column(
        String(length=32), nullable=True
    )
    block_hash_revision: Mapped[str | None] = mapped_column(
        String(length=64), nullable=True
    )
    block_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)

    user: Mapped[User] = relationship(lazy="joined")
    rom: Mapped[Rom] = relationship(lazy="joined")
    components: Mapped[list[DownloadManifestComponent]] = relationship(
        back_populates="manifest",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    archive_entries: Mapped[list[DownloadManifestArchiveEntry]] = relationship(
        back_populates="manifest",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="DownloadManifestArchiveEntry.ordinal",
    )
    order: Mapped[DownloadManifestOrder | None] = relationship(
        back_populates="manifest",
        cascade="all, delete-orphan",
        lazy="selectin",
        uselist=False,
    )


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
        Index(
            "ix_download_manifest_plan_entries_order_kind",
            "order_id",
            "kind",
        ),
        Index(
            "ix_download_manifest_plan_entries_source_version",
            "source_version_id",
        ),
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


class DownloadManifestComponent(BaseModel):
    __tablename__ = "download_manifest_components"
    __table_args__ = (
        UniqueConstraint(
            "manifest_id",
            "component_id",
            name="uq_download_manifest_components_manifest_component",
        ),
        UniqueConstraint(
            "id",
            "component_id",
            name="uq_download_manifest_components_id_component",
        ),
        UniqueConstraint(
            "id",
            "manifest_id",
            name="uq_download_manifest_components_id_manifest",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    manifest_id: Mapped[str] = mapped_column(
        ForeignKey("download_manifests.id", ondelete="CASCADE")
    )
    component_id: Mapped[int] = mapped_column(
        ForeignKey("rom_components.id", ondelete="RESTRICT")
    )

    manifest: Mapped[DownloadManifest] = relationship(back_populates="components")
    component: Mapped[RomComponent] = relationship(lazy="joined")
    members: Mapped[list[DownloadManifestMember]] = relationship(
        back_populates="component",
        cascade="all, delete-orphan",
        lazy="selectin",
        foreign_keys="DownloadManifestMember.download_manifest_component_id",
    )


class DownloadManifestMember(BaseModel):
    __tablename__ = "download_manifest_members"
    __table_args__ = (
        UniqueConstraint(
            "download_manifest_component_id",
            "manifest_member_id",
            name="uq_download_manifest_members_manifest_member",
        ),
        UniqueConstraint(
            "id",
            "download_manifest_component_id",
            name="uq_download_manifest_members_id_component",
        ),
        UniqueConstraint(
            "download_manifest_component_id",
            "destination",
            name="uq_download_manifest_members_manifest_destination",
        ),
        CheckConstraint(
            "length(snapshot) >= 2", name="ck_download_manifest_members_snapshot"
        ),
        UniqueConstraint("public_id", name="uq_download_manifest_members_public_id"),
        ForeignKeyConstraint(
            ["download_manifest_component_id", "component_id"],
            [
                "download_manifest_components.id",
                "download_manifest_components.component_id",
            ],
            name="fk_download_manifest_members_selected_component",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["manifest_member_id", "component_id"],
            [
                "rom_component_manifest_members.id",
                "rom_component_manifest_members.component_id",
            ],
            name="fk_download_manifest_members_source_component",
            ondelete="RESTRICT",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    public_id: Mapped[str] = mapped_column(
        String(length=36), default=lambda: str(uuid.uuid4()), nullable=False
    )
    download_manifest_component_id: Mapped[int] = mapped_column(
        ForeignKey("download_manifest_components.id", ondelete="CASCADE")
    )
    manifest_member_id: Mapped[int] = mapped_column(
        ForeignKey("rom_component_manifest_members.id", ondelete="RESTRICT")
    )
    source_version_id: Mapped[str | None] = mapped_column(
        ForeignKey("download_source_versions.id", ondelete="RESTRICT"), nullable=True
    )
    component_id: Mapped[int] = mapped_column(Integer, nullable=False)
    destination: Mapped[str] = mapped_column(String(length=700), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(length=64), nullable=False)
    snapshot: Mapped[str] = mapped_column(String(length=255), nullable=False)
    mtime_ns: Mapped[int] = mapped_column(BigInteger, nullable=False)
    device: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    inode: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    immutable_generation: Mapped[str | None] = mapped_column(
        String(length=512), nullable=True
    )
    source_version: Mapped[DownloadSourceVersion | None] = relationship(lazy="joined")

    component: Mapped[DownloadManifestComponent] = relationship(
        back_populates="members",
        foreign_keys=lambda: [DownloadManifestMember.download_manifest_component_id],
    )
    manifest_member: Mapped[RomComponentManifestMember] = relationship(
        lazy="joined",
        foreign_keys=lambda: [DownloadManifestMember.manifest_member_id],
    )
    archive_entry: Mapped[DownloadManifestArchiveEntry | None] = relationship(
        back_populates="member",
        lazy="selectin",
        uselist=False,
        foreign_keys="DownloadManifestArchiveEntry.download_manifest_member_id",
    )
    block_digests: Mapped[list[DownloadManifestBlockDigest]] = relationship(
        back_populates="member",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="DownloadManifestBlockDigest.ordinal",
    )

    @validates("sha256")
    def validate_sha256(self, _key: str, value: str) -> str:
        if len(value) != 64 or any(
            character not in "0123456789abcdef" for character in value
        ):
            raise ValueError(
                "sha256 must be a lowercase 64-character hexadecimal digest"
            )
        return value

    @validates("snapshot")
    def validate_snapshot(self, _key: str, value: str) -> str:
        if len(value) < 2 or not (value.startswith('"') and value.endswith('"')):
            raise ValueError("snapshot must be a quoted strong validator")
        return value


class DownloadManifestArchiveEntry(BaseModel):
    """Persisted ZIP64 record boundaries for one immutable manifest member."""

    __tablename__ = "download_manifest_archive_entries"
    __table_args__ = (
        UniqueConstraint(
            "manifest_id",
            "ordinal",
            name="uq_download_manifest_archive_entries_manifest_ordinal",
        ),
        UniqueConstraint(
            "manifest_id",
            "download_manifest_member_id",
            name="uq_download_manifest_archive_entries_manifest_member",
        ),
        CheckConstraint(
            "ordinal >= 0", name="ck_download_manifest_archive_entries_ordinal"
        ),
        CheckConstraint(
            "crc32 >= 0 AND crc32 <= 4294967295",
            name="ck_download_manifest_archive_entries_crc32",
        ),
        CheckConstraint(
            "data_length >= 0", name="ck_download_manifest_archive_entries_length"
        ),
        ForeignKeyConstraint(
            ["manifest_id"],
            ["download_manifests.id"],
            name="fk_download_manifest_archive_entries_manifest",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["download_manifest_component_id", "manifest_id"],
            [
                "download_manifest_components.id",
                "download_manifest_components.manifest_id",
            ],
            name="fk_download_manifest_archive_entries_component",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["download_manifest_member_id", "download_manifest_component_id"],
            [
                "download_manifest_members.id",
                "download_manifest_members.download_manifest_component_id",
            ],
            name="fk_download_manifest_archive_entries_member",
            ondelete="RESTRICT",
        ),
        Index(
            "ix_download_manifest_archive_entries_manifest_ordinal",
            "manifest_id",
            "ordinal",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    manifest_id: Mapped[str] = mapped_column(String(length=36), nullable=False)
    download_manifest_component_id: Mapped[int] = mapped_column(Integer, nullable=False)
    download_manifest_member_id: Mapped[int] = mapped_column(Integer, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    crc32: Mapped[int] = mapped_column(BigInteger, nullable=False)
    local_header_offset: Mapped[int] = mapped_column(BigInteger, nullable=False)
    data_offset: Mapped[int] = mapped_column(BigInteger, nullable=False)
    data_length: Mapped[int] = mapped_column(BigInteger, nullable=False)
    central_directory_offset: Mapped[int] = mapped_column(BigInteger, nullable=False)
    central_directory_length: Mapped[int] = mapped_column(BigInteger, nullable=False)

    manifest: Mapped[DownloadManifest] = relationship(back_populates="archive_entries")
    member: Mapped[DownloadManifestMember] = relationship(
        back_populates="archive_entry",
        foreign_keys=[download_manifest_member_id],
    )


class DownloadManifestBlockDigest(BaseModel):
    """One ordered SHA-256 block from a manifest member capture pass."""

    __tablename__ = "download_manifest_block_digests"
    __table_args__ = (
        UniqueConstraint(
            "download_manifest_member_id",
            "ordinal",
            name="uq_download_manifest_block_digests_member_ordinal",
        ),
        CheckConstraint(
            "ordinal >= 0", name="ck_download_manifest_block_digests_ordinal"
        ),
        CheckConstraint(
            "byte_length > 0", name="ck_download_manifest_block_digests_length"
        ),
        CheckConstraint(
            "length(sha256) = 64 AND sha256 = lower(sha256)",
            name="ck_download_manifest_block_digests_sha256",
        ),
        Index(
            "ix_download_manifest_block_digests_member_ordinal",
            "download_manifest_member_id",
            "ordinal",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    download_manifest_member_id: Mapped[int] = mapped_column(
        ForeignKey("download_manifest_members.id", ondelete="CASCADE"), nullable=False
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    byte_length: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(String(length=64), nullable=False)

    member: Mapped[DownloadManifestMember] = relationship(
        back_populates="block_digests"
    )

    @validates("sha256")
    def validate_sha256(self, _key: str, value: str) -> str:
        if len(value) != 64 or any(
            character not in "0123456789abcdef" for character in value
        ):
            raise ValueError(
                "sha256 must be a lowercase 64-character hexadecimal digest"
            )
        return value


@event.listens_for(DownloadManifestMember, "before_insert")
def set_download_manifest_member_component_id(
    _mapper, _connection, member: DownloadManifestMember
) -> None:
    if member.component_id is None and member.component is not None:
        member.component_id = member.component.component_id
