"""ROM file, audio-track-tag and local background-audio selection models."""

from __future__ import annotations

from functools import cached_property
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    Enum,
    Float,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import FILE_NAME_MAX_LENGTH, FILE_PATH_MAX_LENGTH, BaseModel
from models.rom._shared import (
    AUDIO_TAG_MAX_LENGTH,
    INCARNATION_TOKEN_LENGTH,
    RomArchiveMember,
    RomFileCategory,
)
from utils.database import CustomJSON

if TYPE_CHECKING:
    from models.rom._aggregate import Rom


class RomFile(BaseModel):
    __tablename__ = "rom_files"

    __table_args__ = (
        Index("uq_rom_files_incarnation_token", "incarnation_token", unique=True),
        Index("idx_rom_files_rom_id", "rom_id"),
        # Searching the gallery by a hash digest
        Index("idx_rom_files_crc_hash", "crc_hash"),
        Index("idx_rom_files_md5_hash", "md5_hash"),
        Index("idx_rom_files_sha1_hash", "sha1_hash"),
        Index("idx_rom_files_ra_hash", "ra_hash"),
        Index("idx_rom_files_chd_sha1_hash", "chd_sha1_hash"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    incarnation_token: Mapped[str] = mapped_column(
        String(length=INCARNATION_TOKEN_LENGTH), nullable=False
    )
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    file_name: Mapped[str] = mapped_column(String(length=FILE_NAME_MAX_LENGTH))
    file_path: Mapped[str] = mapped_column(String(length=FILE_PATH_MAX_LENGTH))
    file_size_bytes: Mapped[int] = mapped_column(BigInteger(), default=0)
    last_modified: Mapped[float | None] = mapped_column(default=None)
    crc_hash: Mapped[str | None] = mapped_column(String(100))
    md5_hash: Mapped[str | None] = mapped_column(String(100))
    sha1_hash: Mapped[str | None] = mapped_column(String(100))
    ra_hash: Mapped[str | None] = mapped_column(String(100))
    chd_sha1_hash: Mapped[str | None] = mapped_column(String(100))
    archive_members: Mapped[list[RomArchiveMember] | None] = mapped_column(
        CustomJSON(), default=None, nullable=True
    )
    category: Mapped[RomFileCategory | None] = mapped_column(
        Enum(RomFileCategory), default=None
    )
    missing_from_fs: Mapped[bool] = mapped_column(default=False, nullable=False)

    rom: Mapped[Rom] = relationship(back_populates="files")
    track_meta: Mapped[TrackMeta | None] = relationship(
        back_populates="rom_file",
        uselist=False,
        cascade="all, delete-orphan",
    )
    local_background_audio: Mapped[list[RomLocalBackgroundAudio]] = relationship(
        lazy="raise",
        back_populates="rom_file",
        cascade="all, delete-orphan",
    )

    @cached_property
    def full_path(self) -> str:
        return f"{self.file_path}/{self.file_name}"

    @cached_property
    def file_name_no_tags(self) -> str:
        from handler.filesystem import fs_rom_handler

        return fs_rom_handler.get_file_name_with_no_tags(self.file_name)

    @cached_property
    def file_name_no_ext(self) -> str:
        from handler.filesystem import fs_rom_handler

        return fs_rom_handler.get_file_name_with_no_extension(self.file_name)

    @cached_property
    def file_extension(self) -> str:
        from handler.filesystem import fs_rom_handler

        return fs_rom_handler.parse_file_extension(self.file_name)

    @cached_property
    def is_nested(self) -> bool:
        return self.file_path.count("/") > 1

    @cached_property
    def is_top_level(self) -> bool:
        # File is the same as the rom's full path, or nested file in the rom's directory
        return self.rom.full_path == (
            self.file_path if self.is_nested else self.full_path
        )

    def file_name_for_download(self, hidden_folder: bool = False) -> str:
        # This needs a trailing slash in the path to work!
        return self.full_path.replace(
            f"{self.rom.full_path}/", ".hidden/" if hidden_folder else ""
        )

    def __repr__(self) -> str:
        return f"{self.file_name} ({self.id} -> {self.rom_id})"


class TrackMeta(BaseModel):
    __tablename__ = "track_meta"

    __table_args__ = (
        Index("idx_track_meta_rom_id", "rom_id"),
        Index("idx_track_meta_duration", "duration_seconds"),
        Index("idx_track_meta_year", "year"),
        Index("idx_track_meta_artist", "artist"),
        Index("idx_track_meta_album", "album"),
    )

    rom_file_id: Mapped[int] = mapped_column(
        ForeignKey("rom_files.id", ondelete="CASCADE"), primary_key=True
    )
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    title: Mapped[str | None] = mapped_column(
        String(length=AUDIO_TAG_MAX_LENGTH), default=None
    )
    artist: Mapped[str | None] = mapped_column(
        String(length=AUDIO_TAG_MAX_LENGTH), default=None
    )
    album: Mapped[str | None] = mapped_column(
        String(length=AUDIO_TAG_MAX_LENGTH), default=None
    )
    genre: Mapped[str | None] = mapped_column(String(length=255), default=None)
    year: Mapped[int | None] = mapped_column(SmallInteger(), default=None)
    track: Mapped[int | None] = mapped_column(SmallInteger(), default=None)
    disc: Mapped[int | None] = mapped_column(SmallInteger(), default=None)
    duration_seconds: Mapped[float | None] = mapped_column(Float(), default=None)
    has_embedded_cover: Mapped[bool] = mapped_column(
        Boolean(), default=False, nullable=False
    )
    cover_path: Mapped[str | None] = mapped_column(String(length=1024), default=None)

    rom_file: Mapped[RomFile] = relationship(back_populates="track_meta")


class RomLocalBackgroundAudio(BaseModel):
    __tablename__ = "rom_local_background_audio"

    __table_args__ = (
        UniqueConstraint(
            "rom_id", "rom_file_id", name="uq_rom_local_background_audio_file"
        ),
        Index("idx_rom_local_background_audio_rom", "rom_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    rom_file_id: Mapped[int] = mapped_column(
        ForeignKey("rom_files.id", ondelete="CASCADE")
    )

    rom: Mapped[Rom] = relationship(back_populates="local_background_audio")
    rom_file: Mapped[RomFile] = relationship(back_populates="local_background_audio")
