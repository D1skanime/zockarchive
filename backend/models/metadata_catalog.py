"""Independent, installation-local storage for curated metadata catalog generations.

Catalog rows deliberately never reuse ROM/provider metadata containers.  A
generation can be staged and verified without affecting local game state; links
only point at already inventoried local targets.
"""

from __future__ import annotations

import enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy import (
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel
from utils.database import CustomJSON


class CatalogTrustLevel(enum.StrEnum):
    LOCAL = "local"
    OFFICIAL = "official"


class CatalogGenerationState(enum.StrEnum):
    STAGED = "staged"
    VERIFIED = "verified"
    ACTIVE = "active"
    RETIRED = "retired"
    FAILED = "failed"


class CatalogEntryState(enum.StrEnum):
    ACTIVE = "active"
    TOMBSTONED = "tombstoned"


class CatalogLinkState(enum.StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    INACTIVE = "inactive"


class CatalogRelease(BaseModel):
    """A named imported or locally exported release, independent of ROM rows."""

    __tablename__ = "metadata_catalog_releases"
    __table_args__ = (
        Index("uq_metadata_catalog_release", "namespace", "release_id", unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    release_id: Mapped[str] = mapped_column(String(120), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(32), nullable=False)
    release_sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    manifest_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    trust_level: Mapped[CatalogTrustLevel] = mapped_column(
        SAEnum(CatalogTrustLevel, native_enum=False), nullable=False
    )
    source_label: Mapped[str] = mapped_column(String(400), nullable=False)
    is_delta: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class CatalogGeneration(BaseModel):
    """A complete immutable projection selected atomically for local lookup."""

    __tablename__ = "metadata_catalog_generations"
    __table_args__ = (
        Index("idx_metadata_catalog_generation_state", "state", "release_id"),
        Index(
            "uq_metadata_catalog_generation_digest",
            "release_id",
            "manifest_digest",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    release_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_releases.id", ondelete="CASCADE"), nullable=False
    )
    manifest_digest: Mapped[str] = mapped_column(String(128), nullable=False)
    state: Mapped[CatalogGenerationState] = mapped_column(
        SAEnum(CatalogGenerationState, native_enum=False), nullable=False
    )
    entry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    activated_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(1000), nullable=True)


class CatalogEntry(BaseModel):
    """One stable catalog identity within one materialized generation."""

    __tablename__ = "metadata_catalog_entries"
    __table_args__ = (
        Index("uq_metadata_catalog_entry", "generation_id", "catalog_id", unique=True),
        Index("idx_metadata_catalog_entry_platform", "generation_id", "platform_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[CatalogEntryState] = mapped_column(
        SAEnum(CatalogEntryState, native_enum=False), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(700), nullable=False)
    platform_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    variant: Mapped[dict] = mapped_column(CustomJSON(), nullable=False, default=dict)
    aliases: Mapped[list] = mapped_column(CustomJSON(), nullable=False, default=list)
    fields: Mapped[dict] = mapped_column(CustomJSON(), nullable=False, default=dict)


class CatalogIdentifier(BaseModel):
    """Contextual external identity, never globally unique across variants."""

    __tablename__ = "metadata_catalog_identifiers"
    __table_args__ = (
        Index(
            "idx_metadata_catalog_identifier_lookup",
            "namespace",
            "value",
            "platform_key",
        ),
        Index(
            "uq_metadata_catalog_identifier",
            "entry_id",
            "namespace",
            "value",
            "context",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"), nullable=False
    )
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    platform_key: Mapped[str | None] = mapped_column(String(120), nullable=True)
    context: Mapped[str] = mapped_column(String(255), nullable=False, default="")


class CatalogLocalizedText(BaseModel):
    """A catalog text with the provenance required for publication review."""

    __tablename__ = "metadata_catalog_localized_texts"
    __table_args__ = (
        Index("uq_metadata_catalog_text", "entry_id", "field", "locale", unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"), nullable=False
    )
    field: Mapped[str] = mapped_column(String(64), nullable=False)
    locale: Mapped[str] = mapped_column(String(35), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[dict] = mapped_column(CustomJSON(), nullable=False, default=dict)


class CatalogRelationship(BaseModel):
    """A generation-local relation between stable catalog identities."""

    __tablename__ = "metadata_catalog_relationships"
    __table_args__ = (
        Index(
            "uq_metadata_catalog_relationship",
            "entry_id",
            "target_catalog_id",
            "relation",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"), nullable=False
    )
    target_catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    relation: Mapped[str] = mapped_column(String(64), nullable=False)


class CatalogLocalLink(BaseModel):
    """An explicit local association or rejection, guarded from cross-target links."""

    __tablename__ = "metadata_catalog_local_links"
    __table_args__ = (
        CheckConstraint(
            "(rom_id IS NOT NULL AND component_id IS NULL) OR (rom_id IS NULL AND component_id IS NOT NULL)",
            name="ck_metadata_catalog_link_one_target",
        ),
        Index("uq_metadata_catalog_rom_link", "rom_id", unique=True),
        Index("uq_metadata_catalog_component_link", "component_id", unique=True),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rom_id: Mapped[int | None] = mapped_column(
        ForeignKey("roms.id", ondelete="CASCADE")
    )
    component_id: Mapped[int | None] = mapped_column(
        ForeignKey("rom_components.id", ondelete="CASCADE")
    )
    state: Mapped[CatalogLinkState] = mapped_column(
        SAEnum(CatalogLinkState, native_enum=False), nullable=False
    )
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    expected_version: Mapped[int | None] = mapped_column(Integer, nullable=True)


class CatalogCurationDraft(BaseModel):
    """Private, rights-reviewed export selection, never an official release."""

    __tablename__ = "metadata_catalog_curation_drafts"
    __table_args__ = (
        CheckConstraint(
            "(rom_id IS NOT NULL AND component_id IS NULL) OR (rom_id IS NULL AND component_id IS NOT NULL)",
            name="ck_metadata_catalog_draft_one_target",
        ),
        Index(
            "uq_metadata_catalog_draft_catalog", "namespace", "catalog_id", unique=True
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rom_id: Mapped[int | None] = mapped_column(
        ForeignKey("roms.id", ondelete="SET NULL")
    )
    component_id: Mapped[int | None] = mapped_column(
        ForeignKey("rom_components.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    source_label: Mapped[str] = mapped_column(String(400), nullable=False)


class CatalogCurationField(BaseModel):
    """Per-field rights evidence for a private curation draft."""

    __tablename__ = "metadata_catalog_curation_fields"
    __table_args__ = (
        Index(
            "uq_metadata_catalog_draft_field",
            "draft_id",
            "field",
            "locale",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    draft_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_curation_drafts.id", ondelete="CASCADE"),
        nullable=False,
    )
    field: Mapped[str] = mapped_column(String(64), nullable=False)
    locale: Mapped[str] = mapped_column(String(35), nullable=False, default="")
    value: Mapped[str] = mapped_column(Text, nullable=False)
    provenance: Mapped[dict] = mapped_column(CustomJSON(), nullable=False, default=dict)
    rights_confirmed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
