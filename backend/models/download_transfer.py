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
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import BaseModel, utc_now

if TYPE_CHECKING:
    from models.download_manifest import DownloadManifest
    from models.rom import Rom
    from models.user import User


class DownloadTransferMode(enum.StrEnum):
    STANDARD = "standard"
    ENHANCED = "enhanced"


class DownloadTransferSessionStatus(enum.StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"
    EXPIRED = "expired"
    STALE = "stale"


class DownloadTransferSessionResult(enum.StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DownloadTransferItemStatus(enum.StrEnum):
    QUEUED = "queued"
    ACTIVE = "active"
    HANDED_TO_BROWSER = "handed_to_browser"
    SERVED = "served"
    VERIFIED = "verified"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    FAILED = "failed"
    STALE = "stale"


class DownloadOrderStatus(enum.StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"
    STALE = "stale"


class DownloadOrderEntryStatus(enum.StrEnum):
    QUEUED = "queued"
    ACTIVE = "active"
    COMPLETED = "completed"
    VERIFIED = "verified"
    CANCELLED = "cancelled"
    FAILED = "failed"


class DownloadOrderAttemptStatus(enum.StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class DownloadOrderFactKind(enum.StrEnum):
    DURABLE = "durable"
    VERIFIED = "verified"


class DownloadTransferSession(BaseModel):
    __tablename__ = "download_transfer_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    rom_id: Mapped[int] = mapped_column(
        ForeignKey("roms.id", ondelete="CASCADE"), index=True
    )
    manifest_id: Mapped[str] = mapped_column(
        ForeignKey("download_manifests.id", ondelete="CASCADE"), index=True
    )
    parent_session_id: Mapped[str | None] = mapped_column(
        ForeignKey("download_transfer_sessions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    attempt_no: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    mode: Mapped[DownloadTransferMode] = mapped_column(
        Enum(
            DownloadTransferMode,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadtransfermode",
            values_callable=lambda values: [value.value for value in values],
        ),
        nullable=False,
    )
    status: Mapped[DownloadTransferSessionStatus] = mapped_column(
        Enum(
            DownloadTransferSessionStatus,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadtransfersessionstatus",
            values_callable=lambda values: [value.value for value in values],
        ),
        default=DownloadTransferSessionStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    result: Mapped[DownloadTransferSessionResult | None] = mapped_column(
        Enum(
            DownloadTransferSessionResult,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadtransfersessionresult",
            values_callable=lambda values: [value.value for value in values],
        ),
        nullable=True,
    )
    selected_items: Mapped[int] = mapped_column(Integer, nullable=False)
    selected_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    observed_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(default=utc_now, nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(
        default=utc_now, onupdate=utc_now, nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)
    dismissed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    user: Mapped[User] = relationship(lazy="joined")
    rom: Mapped[Rom] = relationship(lazy="joined")
    manifest: Mapped[DownloadManifest] = relationship(lazy="joined")
    items: Mapped[list[DownloadTransferItem]] = relationship(
        back_populates="session", cascade="all, delete-orphan", lazy="selectin"
    )
    events: Mapped[list[DownloadTransferEvent]] = relationship(
        back_populates="session", cascade="all, delete-orphan", lazy="selectin"
    )
    parent_session: Mapped[DownloadTransferSession | None] = relationship(
        remote_side="DownloadTransferSession.id",
        lazy="joined",
    )


class DownloadTransferItem(BaseModel):
    __tablename__ = "download_transfer_items"
    __table_args__ = (
        UniqueConstraint(
            "session_id", "manifest_member_id", name="uq_download_transfer_item_member"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("download_transfer_sessions.id", ondelete="CASCADE"), index=True
    )
    manifest_member_id: Mapped[int] = mapped_column(
        ForeignKey("download_manifest_members.id", ondelete="RESTRICT"), nullable=False
    )
    manifest_member_public_id: Mapped[str] = mapped_column(String(36), nullable=False)
    expected_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    expected_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    observed_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    status: Mapped[DownloadTransferItemStatus] = mapped_column(
        Enum(
            DownloadTransferItemStatus,
            native_enum=False,
            create_constraint=True,
            length=24,
            name="downloadtransferitemstatus",
            values_callable=lambda values: [value.value for value in values],
        ),
        default=DownloadTransferItemStatus.QUEUED,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    last_activity_at: Mapped[datetime | None] = mapped_column(nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)
    dismissed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    session: Mapped[DownloadTransferSession] = relationship(back_populates="items")
    events: Mapped[list[DownloadTransferEvent]] = relationship(
        back_populates="item", cascade="all, delete-orphan", lazy="selectin"
    )


class DownloadTransferEvent(BaseModel):
    __tablename__ = "download_transfer_events"
    __table_args__ = (
        UniqueConstraint(
            "session_id", "ordinal", name="uq_download_transfer_event_ordinal"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("download_transfer_sessions.id", ondelete="CASCADE"), index=True
    )
    item_id: Mapped[int] = mapped_column(
        ForeignKey("download_transfer_items.id", ondelete="CASCADE"), index=True
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    event_type: Mapped[str] = mapped_column(String(24), nullable=False)
    observed_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(default=utc_now, nullable=False)

    session: Mapped[DownloadTransferSession] = relationship(back_populates="events")
    item: Mapped[DownloadTransferItem] = relationship(back_populates="events")


class DownloadOrder(BaseModel):
    """A user-owned execution record for an immutable manifest transfer plan."""

    __tablename__ = "download_orders"
    __table_args__ = (
        Index("ix_download_orders_user_status", "user_id", "status"),
        Index("ix_download_orders_manifest_mode", "manifest_id", "mode"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    manifest_id: Mapped[str] = mapped_column(
        ForeignKey("download_manifests.id", ondelete="CASCADE"), nullable=False
    )
    manifest_order_id: Mapped[str] = mapped_column(
        ForeignKey("download_manifest_orders.id", ondelete="RESTRICT"), nullable=False
    )
    mode: Mapped[DownloadTransferMode] = mapped_column(
        Enum(
            DownloadTransferMode,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadordermode",
            values_callable=lambda values: [value.value for value in values],
        ),
        nullable=False,
    )
    status: Mapped[DownloadOrderStatus] = mapped_column(
        Enum(
            DownloadOrderStatus,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadorderstatus",
            values_callable=lambda values: [value.value for value in values],
        ),
        default=DownloadOrderStatus.ACTIVE,
        nullable=False,
    )
    dismissed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    user: Mapped[User] = relationship(lazy="joined")
    rom: Mapped[Rom] = relationship(lazy="joined")
    manifest: Mapped[DownloadManifest] = relationship(lazy="joined")
    entries: Mapped[list[DownloadOrderEntry]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="DownloadOrderEntry.ordinal",
    )


class DownloadOrderEntry(BaseModel):
    """Current durable state and retained visibility for one manifest-plan entry."""

    __tablename__ = "download_order_entries"
    __table_args__ = (
        UniqueConstraint(
            "order_id", "plan_entry_id", name="uq_download_order_entry_plan"
        ),
        CheckConstraint("durable_bytes >= 0", name="ck_download_order_entries_durable"),
        CheckConstraint(
            "verified_bytes >= 0", name="ck_download_order_entries_verified"
        ),
        Index("ix_download_order_entries_order_status", "order_id", "status"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    order_id: Mapped[str] = mapped_column(
        ForeignKey("download_orders.id", ondelete="CASCADE"), nullable=False
    )
    plan_entry_id: Mapped[int] = mapped_column(
        ForeignKey("download_manifest_plan_entries.id", ondelete="RESTRICT"),
        nullable=False,
    )
    public_id: Mapped[str] = mapped_column(
        String(36), default=lambda: str(uuid.uuid4()), unique=True, nullable=False
    )
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[DownloadOrderEntryStatus] = mapped_column(
        Enum(
            DownloadOrderEntryStatus,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadorderentrystatus",
            values_callable=lambda values: [value.value for value in values],
        ),
        default=DownloadOrderEntryStatus.QUEUED,
        nullable=False,
    )
    durable_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    verified_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    claim_token: Mapped[str | None] = mapped_column(String(36), nullable=True)
    dismissed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    order: Mapped[DownloadOrder] = relationship(back_populates="entries")
    attempts: Mapped[list[DownloadOrderAttempt]] = relationship(
        back_populates="entry",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="DownloadOrderAttempt.sequence",
    )


class DownloadOrderAttempt(BaseModel):
    """Immutable attempt lineage, separate from the entry's durable totals."""

    __tablename__ = "download_order_attempts"
    __table_args__ = (
        UniqueConstraint(
            "entry_id", "sequence", name="uq_download_order_attempt_sequence"
        ),
        CheckConstraint(
            "observed_bytes >= 0", name="ck_download_order_attempts_observed"
        ),
        Index("ix_download_order_attempts_entry_status", "entry_id", "status"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    entry_id: Mapped[str] = mapped_column(
        ForeignKey("download_order_entries.id", ondelete="CASCADE"), nullable=False
    )
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[DownloadOrderAttemptStatus] = mapped_column(
        Enum(
            DownloadOrderAttemptStatus,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadorderattemptstatus",
            values_callable=lambda values: [value.value for value in values],
        ),
        default=DownloadOrderAttemptStatus.ACTIVE,
        nullable=False,
    )
    observed_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(nullable=True)
    entry: Mapped[DownloadOrderEntry] = relationship(back_populates="attempts")
    observations: Mapped[list[DownloadOrderObservation]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", lazy="selectin"
    )
    facts: Mapped[list[DownloadOrderPartFact]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", lazy="selectin"
    )


class DownloadOrderObservation(BaseModel):
    """Server-observed delivery interval, never used as a durable byte total."""

    __tablename__ = "download_order_observations"
    __table_args__ = (
        CheckConstraint(
            "byte_offset >= 0", name="ck_download_order_observations_offset"
        ),
        CheckConstraint(
            "byte_length >= 0", name="ck_download_order_observations_length"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[str] = mapped_column(
        ForeignKey("download_order_attempts.id", ondelete="CASCADE"), nullable=False
    )
    byte_offset: Mapped[int] = mapped_column(BigInteger, nullable=False)
    byte_length: Mapped[int] = mapped_column(BigInteger, nullable=False)
    attempt: Mapped[DownloadOrderAttempt] = relationship(back_populates="observations")


class DownloadOrderPartFact(BaseModel):
    """A local durable or verified part claim, with no browser handle or path."""

    __tablename__ = "download_order_part_facts"
    __table_args__ = (
        UniqueConstraint("attempt_id", "kind", name="uq_download_order_part_fact_kind"),
        CheckConstraint("byte_length >= 0", name="ck_download_order_part_facts_length"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[str] = mapped_column(
        ForeignKey("download_order_attempts.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[DownloadOrderFactKind] = mapped_column(
        Enum(
            DownloadOrderFactKind,
            native_enum=False,
            create_constraint=True,
            length=16,
            name="downloadorderfactkind",
            values_callable=lambda values: [value.value for value in values],
        ),
        nullable=False,
    )
    byte_length: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    attempt: Mapped[DownloadOrderAttempt] = relationship(back_populates="facts")
