"""Private, revision-bound package preparation and bounded output shards."""

from sqlalchemy import (
    JSON,
    Boolean,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogPublication(BaseModel):
    __tablename__ = "metadata_catalog_publications"
    __table_args__ = (
        Index("idx_catalog_publication_release", "namespace", "release_id", "state"),
        Index("idx_catalog_publication_actor_page", "actor_id", "id"),
        Index(
            "idx_catalog_publication_history",
            "actor_id",
            "namespace",
            "created_at",
            "id",
        ),
        Index(
            "uq_catalog_publication_selection_attempt",
            "selection_id",
            "preview_attempt",
            unique=True,
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    actor_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    credential_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    selection_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_editorial_selections.id", ondelete="CASCADE"),
        nullable=False,
    )
    selection_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    preview_attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    projection_version: Mapped[int] = mapped_column(Integer, nullable=False)
    global_projection_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    namespace_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    namespace: Mapped[str] = mapped_column(String(120), nullable=False)
    base_manifest_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    base_public_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    release_id: Mapped[str] = mapped_column(String(120), nullable=False)
    release_sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False)
    kind: Mapped[str] = mapped_column(
        String(32), nullable=False, default="contribution_delta"
    )
    evidence_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evidence_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evidence_review_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    evidence_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    preview_counts: Mapped[dict] = mapped_column(JSON, nullable=False)
    processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    included: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    manifest: Mapped[str | None] = mapped_column(
        Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb"), nullable=True
    )
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    lease_token: Mapped[str | None] = mapped_column(String(36), nullable=True)


class CatalogPublicationShard(BaseModel):
    __tablename__ = "metadata_catalog_publication_shards"
    publication_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_publications.id", ondelete="CASCADE"),
        primary_key=True,
    )
    ordinal: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_count: Mapped[int] = mapped_column(Integer, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[bytes] = mapped_column(LargeBinary(4 * 1024 * 1024), nullable=False)


class CatalogPublicationChange(BaseModel):
    """Immutable public change metadata and included values for one checked field."""

    __tablename__ = "metadata_catalog_publication_changes"
    __table_args__ = (
        Index(
            "idx_catalog_publication_change_outcome",
            "publication_id",
            "outcome",
            "field_id",
        ),
        Index(
            "idx_catalog_publication_change_field",
            "publication_id",
            "field_name",
            "locale",
            "field_id",
        ),
        Index(
            "idx_catalog_publication_change_platform",
            "publication_id",
            "platform",
            "field_id",
        ),
    )
    publication_id: Mapped[str] = mapped_column(
        ForeignKey("metadata_catalog_publications.id", ondelete="CASCADE"),
        primary_key=True,
    )
    field_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    field_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    field_name: Mapped[str] = mapped_column(String(64), nullable=False)
    locale: Mapped[str] = mapped_column(String(35), nullable=False)
    platform: Mapped[str | None] = mapped_column(String(120), nullable=True)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    valid_until: Mapped[str | None] = mapped_column(String(40), nullable=True)
    old_value: Mapped[str | None] = mapped_column(
        Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb"), nullable=True
    )
    proposed_value: Mapped[str | None] = mapped_column(
        Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb"), nullable=True
    )
