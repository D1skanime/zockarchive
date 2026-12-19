"""PC component aggregate: manifest members, metadata, local/owned media and notes.

A ROM's PC inventory is modelled as one or more `RomComponent` rows (base game,
update, DLC, ...), each owning its own manifest, metadata and media. This
module keeps that family together since the classes only make sense as a unit.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy import (
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import FILE_NAME_MAX_LENGTH, FILE_PATH_MAX_LENGTH, BaseModel
from models.rom._shared import (
    PC_COMPONENT_PATH_MAX_LENGTH,
    DownloadCategory,
    DownloadMemberClassification,
    DownloadReadiness,
    RomComponentKind,
    RomComponentLocalMediaRole,
    RomComponentOwnedMediaOrigin,
    RomComponentOwnedMediaRole,
)
from utils.database import CustomJSON

if TYPE_CHECKING:
    from models.download_source_version import DownloadSourceVersion
    from models.rom._aggregate import Rom
    from models.user import User


class RomComponent(BaseModel):
    """A scanned content group with persisted browser-download suitability.

    ``download_readiness`` is derived from manifest structure, never from a
    size or member-count threshold. Source evidence remains authoritative in
    ``DownloadSourceVersion`` because it is version-specific.
    """

    __tablename__ = "rom_components"

    __table_args__ = (
        UniqueConstraint(
            "rom_id", "relative_path", name="uq_rom_components_rom_relative_path"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    rom_id: Mapped[int] = mapped_column(ForeignKey("roms.id", ondelete="CASCADE"))
    relative_path: Mapped[str] = mapped_column(
        String(length=PC_COMPONENT_PATH_MAX_LENGTH)
    )
    kind: Mapped[RomComponentKind] = mapped_column(
        SAEnum(
            RomComponentKind,
            values_callable=lambda kinds: [kind.value for kind in kinds],
            name="romcomponentkind",
        )
    )
    download_readiness: Mapped[DownloadReadiness] = mapped_column(
        SAEnum(
            DownloadReadiness,
            values_callable=lambda values: [value.value for value in values],
            name="downloadreadiness",
            native_enum=False,
        ),
        default=DownloadReadiness.UNKNOWN,
        nullable=False,
    )
    manual_path: Mapped[str | None] = mapped_column(Text, default=None)
    active_owned_cover_media_id: Mapped[int | None] = mapped_column(
        ForeignKey("rom_component_owned_media.id", ondelete="SET NULL"), default=None
    )

    rom: Mapped[Rom] = relationship(back_populates="components")
    manifest_members: Mapped[list[RomComponentManifestMember]] = relationship(
        lazy="raise",
        back_populates="component",
        cascade="all, delete-orphan",
        order_by="RomComponentManifestMember.relative_path",
    )
    component_metadata: Mapped[RomComponentMetadata | None] = relationship(
        lazy="raise",
        back_populates="component",
        cascade="all, delete-orphan",
        uselist=False,
    )
    local_media: Mapped[list[RomComponentLocalMedia]] = relationship(
        lazy="raise",
        back_populates="component",
        cascade="all, delete-orphan",
        order_by="RomComponentLocalMedia.id",
    )
    owned_media: Mapped[list[RomComponentOwnedMedia]] = relationship(
        lazy="raise",
        back_populates="component",
        cascade="all, delete-orphan",
        order_by="RomComponentOwnedMedia.id",
        foreign_keys="RomComponentOwnedMedia.component_id",
    )
    active_owned_cover_media: Mapped["RomComponentOwnedMedia | None"] = relationship(
        foreign_keys=[active_owned_cover_media_id], post_update=True
    )
    notes: Mapped[list[RomComponentNote]] = relationship(
        lazy="raise",
        back_populates="component",
        cascade="all, delete-orphan",
        order_by="RomComponentNote.updated_at.desc()",
    )

    @property
    def available_manifest_members(self) -> list[RomComponentManifestMember]:
        return [
            member for member in self.manifest_members if not member.missing_from_fs
        ]


class RomComponentManifestMember(BaseModel):
    """One source member with scanner facts and an optional operator category.

    The detected category is refreshed from the current manifest. A manual
    category is deliberately independent so a later scan cannot silently
    overwrite an operator correction.
    """

    __tablename__ = "rom_component_manifest_members"

    __table_args__ = (
        UniqueConstraint(
            "component_id",
            "relative_path",
            name="uq_rom_component_manifest_members_component_relative_path",
        ),
        UniqueConstraint(
            "id",
            "component_id",
            name="uq_rom_component_manifest_members_id_component",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    component_id: Mapped[int] = mapped_column(
        ForeignKey("rom_components.id", ondelete="CASCADE")
    )
    relative_path: Mapped[str] = mapped_column(
        String(length=PC_COMPONENT_PATH_MAX_LENGTH)
    )
    size_bytes: Mapped[int] = mapped_column(BigInteger(), nullable=False)
    sha256: Mapped[str] = mapped_column(String(length=64), nullable=False)
    missing_from_fs: Mapped[bool] = mapped_column(default=False, nullable=False)
    detected_download_category: Mapped[DownloadCategory] = mapped_column(
        SAEnum(
            DownloadCategory,
            values_callable=lambda values: [value.value for value in values],
            name="downloadcategory",
            native_enum=False,
        ),
        default=DownloadCategory.UNASSIGNED,
        nullable=False,
    )
    manual_download_category: Mapped[DownloadCategory | None] = mapped_column(
        SAEnum(
            DownloadCategory,
            values_callable=lambda values: [value.value for value in values],
            name="downloadcategory",
            native_enum=False,
        ),
        nullable=True,
    )
    download_classification: Mapped[DownloadMemberClassification] = mapped_column(
        SAEnum(
            DownloadMemberClassification,
            values_callable=lambda values: [value.value for value in values],
            name="downloadmemberclassification",
            native_enum=False,
        ),
        default=DownloadMemberClassification.UNASSIGNED,
        nullable=False,
    )

    component: Mapped[RomComponent] = relationship(back_populates="manifest_members")
    source_versions: Mapped[list["DownloadSourceVersion"]] = relationship(
        back_populates="manifest_member", lazy="selectin"
    )

    @property
    def download_category(self) -> DownloadCategory:
        """Return the manual category when set, otherwise the scan result."""
        return self.manual_download_category or self.detected_download_category


class RomComponentMetadata(BaseModel):
    __tablename__ = "rom_component_metadata"

    component_id: Mapped[int] = mapped_column(
        ForeignKey("rom_components.id", ondelete="CASCADE"), primary_key=True
    )
    igdb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    moby_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    sgdb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    launchbox_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    steam_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    steam_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    name: Mapped[str | None] = mapped_column(String(length=FILE_NAME_MAX_LENGTH))
    summary: Mapped[str | None] = mapped_column(Text())
    metadata_source: Mapped[str | None] = mapped_column(String(length=100))
    provider_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=None
    )
    manual_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    main_developer: Mapped[str | None] = mapped_column(String(length=255), default=None)
    publishers: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=list)
    themes: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=list)
    pc_release_date: Mapped[int | None] = mapped_column(BigInteger(), default=None)

    component: Mapped[RomComponent] = relationship(back_populates="component_metadata")


class RomComponentLocalMedia(BaseModel):
    __tablename__ = "rom_component_local_media"

    __table_args__ = (
        UniqueConstraint(
            "component_id",
            "source_relative_path",
            "role",
            name="uq_rom_component_local_media_source_role",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    component_id: Mapped[int] = mapped_column(
        ForeignKey("rom_components.id", ondelete="CASCADE")
    )
    source_relative_path: Mapped[str] = mapped_column(
        String(length=PC_COMPONENT_PATH_MAX_LENGTH)
    )
    source_sha256: Mapped[str] = mapped_column(String(length=64))
    owned_path: Mapped[str] = mapped_column(String(length=FILE_PATH_MAX_LENGTH))
    image_type: Mapped[str] = mapped_column(String(length=20))
    role: Mapped[RomComponentLocalMediaRole] = mapped_column(
        SAEnum(
            RomComponentLocalMediaRole,
            values_callable=lambda roles: [role.value for role in roles],
            name="romcomponentlocalmediarole",
        )
    )

    component: Mapped[RomComponent] = relationship(back_populates="local_media")


class RomComponentOwnedMedia(BaseModel):
    __tablename__ = "rom_component_owned_media"

    __table_args__ = (
        Index("idx_rom_component_owned_media_component", "component_id"),
        Index("idx_rom_component_owned_media_origin", "origin"),
        Index(
            "idx_rom_component_owned_media_content_identity",
            "component_id",
            "provider",
            "role",
            "content_sha256",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    component_id: Mapped[int] = mapped_column(
        ForeignKey("rom_components.id", ondelete="CASCADE")
    )
    role: Mapped[RomComponentOwnedMediaRole] = mapped_column(
        SAEnum(
            RomComponentOwnedMediaRole,
            values_callable=lambda roles: [role.value for role in roles],
            name="romcomponentownedmediarole",
            native_enum=False,
            create_constraint=True,
        )
    )
    mime_type: Mapped[str] = mapped_column(String(length=100))
    owned_path: Mapped[str] = mapped_column(String(length=FILE_PATH_MAX_LENGTH))
    origin: Mapped[RomComponentOwnedMediaOrigin] = mapped_column(
        SAEnum(
            RomComponentOwnedMediaOrigin,
            values_callable=lambda origins: [origin.value for origin in origins],
            name="romcomponentownedmediaorigin",
            native_enum=False,
            create_constraint=True,
        )
    )
    provider: Mapped[str | None] = mapped_column(String(length=100), default=None)
    provider_media_id: Mapped[str | None] = mapped_column(
        String(length=450), default=None
    )
    content_sha256: Mapped[str | None] = mapped_column(String(length=64), default=None)

    component: Mapped[RomComponent] = relationship(
        back_populates="owned_media", foreign_keys=[component_id]
    )
    placements: Mapped[list["RomComponentOwnedMediaPlacement"]] = relationship(
        lazy="raise",
        back_populates="media",
        cascade="all, delete-orphan",
        order_by="RomComponentOwnedMediaPlacement.position",
    )


class RomComponentNote(BaseModel):
    __tablename__ = "rom_component_notes"

    __table_args__ = (
        UniqueConstraint(
            "component_id",
            "user_id",
            "title",
            name="uq_rom_component_notes_component_user_title",
        ),
        Index("idx_rom_component_notes_public", "is_public"),
        Index("idx_rom_component_notes_component_user", "component_id", "user_id"),
        Index("idx_rom_component_notes_title", "title"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(length=400))
    content: Mapped[str] = mapped_column(Text)
    is_public: Mapped[bool] = mapped_column(default=False)
    tags: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=list)
    component_id: Mapped[int] = mapped_column(
        ForeignKey("rom_components.id", ondelete="CASCADE")
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))

    component: Mapped[RomComponent] = relationship(back_populates="notes")
    user: Mapped[User] = relationship(lazy="joined")


# Re-export the component-only placement model for existing model imports.
# It is imported after this module has registered RomComponent and the surface
# enum, avoiding a circular declaration while keeping SQLAlchemy relationships
# resolvable by their stable string names.
from models.pc_component_owned_media_placement import (  # noqa: E402
    RomComponentOwnedMediaPlacement,
)
