"""Opaque descriptor-derived directory identity for future rename recovery.

This record is created only after a mapped directory scan completes.  It is
scoped to the trusted storage root, so it cannot turn paths, metadata, or
content observations into a catalog identity.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import BaseModel

if TYPE_CHECKING:
    from models.rom._aggregate import Rom


class RomSourceDirectoryIdentity(BaseModel):
    """Persist one trusted directory descriptor fact for one completed ROM scan."""

    __tablename__ = "rom_source_directory_identities"
    __table_args__ = (
        UniqueConstraint("rom_id", name="uq_rom_source_directory_identities_rom_id"),
        UniqueConstraint(
            "storage_root_id",
            "device",
            "inode",
            name="uq_rom_source_directory_identities_root_device_inode",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(
        ForeignKey("roms.id", ondelete="CASCADE"), nullable=False
    )
    storage_root_id: Mapped[int] = mapped_column(Integer, nullable=False)
    device: Mapped[int] = mapped_column(BigInteger, nullable=False)
    inode: Mapped[int] = mapped_column(BigInteger, nullable=False)

    rom: Mapped[Rom] = relationship(back_populates="source_directory_identity")
