"""Owned (uploaded or provider-sourced) ROM-level media and its placements."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy import (
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from models.base import BaseModel
from models.rom._shared import (
    OWNED_MEDIA_DISPLAY_LABEL_MAX_LENGTH,
    OWNED_MEDIA_PATH_MAX_LENGTH,
    OWNED_MEDIA_PROVIDER_ID_MAX_LENGTH,
    RomOwnedMediaOrigin,
    RomOwnedMediaRole,
    RomOwnedMediaSelectionOrigin,
    RomOwnedMediaSelectionRole,
    RomOwnedMediaState,
    RomOwnedMediaSurface,
    validate_owned_media_display_label,
)

if TYPE_CHECKING:
    from models.rom._aggregate import Rom


class RomOwnedMedia(BaseModel):
    __tablename__ = "rom_owned_media"

    __table_args__ = (
        CheckConstraint(
            "state IN ('active', 'tombstoned')", name="ck_rom_owned_media_state"
        ),
        CheckConstraint(
            "owned_path IS NULL OR (owned_path <> '' AND owned_path NOT LIKE '/%' AND owned_path NOT LIKE '%..%')",
            name="ck_rom_owned_media_owned_path_relative",
        ),
        CheckConstraint(
            "display_label <> ''", name="ck_rom_owned_media_display_label_nonempty"
        ),
        UniqueConstraint(
            "rom_id",
            "provider",
            "provider_media_id",
            name="uq_rom_owned_media_provider_identity",
        ),
        Index("idx_rom_owned_media_rom_state", "rom_id", "state"),
        Index("idx_rom_owned_media_origin", "origin"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    origin: Mapped[RomOwnedMediaOrigin] = mapped_column(
        SAEnum(
            RomOwnedMediaOrigin,
            values_callable=lambda origins: [origin.value for origin in origins],
            name="romownedmediaorigin",
            native_enum=False,
            create_constraint=True,
        )
    )
    role: Mapped[RomOwnedMediaRole] = mapped_column(
        SAEnum(
            RomOwnedMediaRole,
            values_callable=lambda roles: [role.value for role in roles],
            name="romownedmediarole",
            native_enum=False,
            create_constraint=True,
        ),
        default=RomOwnedMediaRole.SCREENSHOT,
    )
    display_label: Mapped[str] = mapped_column(
        String(length=OWNED_MEDIA_DISPLAY_LABEL_MAX_LENGTH), default="Owned media"
    )
    state: Mapped[RomOwnedMediaState] = mapped_column(
        SAEnum(
            RomOwnedMediaState,
            values_callable=lambda states: [state.value for state in states],
            name="romownedmediastate",
            native_enum=False,
            create_constraint=True,
        ),
        default=RomOwnedMediaState.ACTIVE,
    )
    operator_suppressed: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    mime_type: Mapped[str] = mapped_column(String(length=100))
    owned_path: Mapped[str | None] = mapped_column(
        String(length=OWNED_MEDIA_PATH_MAX_LENGTH), default=None
    )
    provider: Mapped[str | None] = mapped_column(String(length=100), default=None)
    provider_media_id: Mapped[str | None] = mapped_column(
        String(length=OWNED_MEDIA_PROVIDER_ID_MAX_LENGTH), default=None
    )
    focus_x: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), default=None)
    focus_y: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), default=None)

    rom: Mapped[Rom] = relationship(back_populates="owned_media", foreign_keys=[rom_id])
    placements: Mapped[list[RomOwnedMediaPlacement]] = relationship(
        lazy="raise",
        back_populates="media",
        cascade="all, delete-orphan",
        order_by="RomOwnedMediaPlacement.position",
    )
    background_audio: Mapped[list[RomOwnedBackgroundAudio]] = relationship(
        lazy="raise",
        back_populates="media",
        cascade="all, delete-orphan",
    )

    @validates("role")
    def validate_role_immutable(
        self, _key: str, role: RomOwnedMediaRole
    ) -> RomOwnedMediaRole:
        if sa_inspect(self).persistent and role != self.role:
            raise ValueError("owned media role is immutable")
        return role

    @validates("display_label")
    def validate_display_label(self, _key: str, label: str) -> str:
        return validate_owned_media_display_label(label)


class RomOwnedMediaPlacement(BaseModel):
    __tablename__ = "rom_owned_media_placements"

    __table_args__ = (
        CheckConstraint("position >= 0", name="ck_rom_owned_media_placements_position"),
        UniqueConstraint(
            "media_id", "surface", name="uq_rom_owned_media_placements_media_surface"
        ),
        UniqueConstraint(
            "rom_id",
            "surface",
            "position",
            name="uq_rom_owned_media_placements_rom_surface_position",
        ),
        Index(
            "idx_rom_owned_media_placements_rom_surface_position",
            "rom_id",
            "surface",
            "position",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    media_id: Mapped[int] = mapped_column(
        ForeignKey("rom_owned_media.id", ondelete="CASCADE")
    )
    surface: Mapped[RomOwnedMediaSurface] = mapped_column(
        SAEnum(
            RomOwnedMediaSurface,
            values_callable=lambda surfaces: [surface.value for surface in surfaces],
            name="romownedmediasurface",
            native_enum=False,
            create_constraint=True,
        )
    )
    position: Mapped[int] = mapped_column(Integer)

    rom: Mapped[Rom] = relationship(back_populates="owned_media_placements")
    media: Mapped[RomOwnedMedia] = relationship(back_populates="placements")


class RomOwnedMediaSelectionState(BaseModel):
    """Durable per-role selection intent, including an intentional empty choice."""

    __tablename__ = "rom_owned_media_selection_states"

    __table_args__ = (
        UniqueConstraint(
            "rom_id",
            "selection_role",
            name="uq_rom_owned_media_selection_state_role",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    selection_role: Mapped[RomOwnedMediaSelectionRole] = mapped_column(
        SAEnum(
            RomOwnedMediaSelectionRole,
            values_callable=lambda roles: [role.value for role in roles],
            name="romownedmediaselectionrole",
            native_enum=False,
            create_constraint=True,
        )
    )
    origin: Mapped[RomOwnedMediaSelectionOrigin] = mapped_column(
        SAEnum(
            RomOwnedMediaSelectionOrigin,
            values_callable=lambda origins: [origin.value for origin in origins],
            name="romownedmediaselectionorigin",
            native_enum=False,
            create_constraint=True,
        )
    )

    rom: Mapped[Rom] = relationship(back_populates="owned_media_selection_states")


class RomOwnedBackgroundAudio(BaseModel):
    __tablename__ = "rom_owned_background_audio"

    __table_args__ = (
        UniqueConstraint(
            "rom_id", "media_id", name="uq_rom_owned_background_audio_media"
        ),
        Index("idx_rom_owned_background_audio_rom", "rom_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    media_id: Mapped[int] = mapped_column(
        ForeignKey("rom_owned_media.id", ondelete="CASCADE")
    )

    rom: Mapped[Rom] = relationship(back_populates="owned_background_audio")
    media: Mapped[RomOwnedMedia] = relationship(back_populates="background_audio")
