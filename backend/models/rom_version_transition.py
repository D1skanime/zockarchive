"""Durable scan provenance for one bounded optimistic-concurrency recovery."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import TIMESTAMP, ForeignKey, Index, String
from sqlalchemy.dialects.mysql import TIMESTAMP as MYSQL_TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel
from models.rom import INCARNATION_TOKEN_LENGTH

_PRECISE_TIMESTAMP = TIMESTAMP(timezone=True).with_variant(
    MYSQL_TIMESTAMP(fsp=6), "mysql", "mariadb"
)


class RomVersionTransition(BaseModel):
    """Record the one scan operation that replaced a ROM version.

    Rows are append-only evidence. They deliberately contain no metadata
    payload, so a stale edit can learn only the canonical version to refresh.
    """

    __tablename__ = "rom_version_transitions"
    __table_args__ = (
        Index(
            "ix_rom_version_transition_lookup",
            "rom_id",
            "incarnation_token",
            "from_updated_at",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    incarnation_token: Mapped[str] = mapped_column(String(INCARNATION_TOKEN_LENGTH))
    from_updated_at: Mapped[datetime] = mapped_column(_PRECISE_TIMESTAMP)
    to_updated_at: Mapped[datetime] = mapped_column(_PRECISE_TIMESTAMP)
    origin: Mapped[str] = mapped_column(String(16), default="scan")
    scan_operation_id: Mapped[str] = mapped_column(
        ForeignKey("scan_operations.id", ondelete="CASCADE")
    )
