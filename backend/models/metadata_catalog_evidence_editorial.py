"""Safe generation-scoped community evidence index and editorial decisions."""

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogEvidenceIndexBuild(BaseModel):
    __tablename__ = "metadata_catalog_evidence_index_builds"
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    cursor_id: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CatalogEvidenceIndex(BaseModel):
    __tablename__ = "metadata_catalog_evidence_index"
    __table_args__ = (
        Index(
            "idx_catalog_evidence_independence_state",
            "independence_key",
            "evidence_state",
            "generation_id",
            "id",
        ),
        Index("idx_catalog_evidence_index_page", "generation_id", "id"),
        Index(
            "idx_catalog_evidence_cat_provider", "generation_id", "cat_provider", "id"
        ),
        Index("idx_catalog_evidence_cat_alias", "generation_id", "cat_alias", "id"),
        Index("idx_catalog_evidence_cat_region", "generation_id", "cat_region", "id"),
        Index("idx_catalog_evidence_cat_edition", "generation_id", "cat_edition", "id"),
        Index("idx_catalog_evidence_cat_unknown", "generation_id", "cat_unknown", "id"),
        Index(
            "idx_catalog_evidence_index_catalog", "generation_id", "catalog_id", "id"
        ),
        Index(
            "idx_catalog_evidence_index_platform",
            "generation_id",
            "platform",
            "provider",
            "id",
        ),
        Index(
            "idx_catalog_evidence_index_source",
            "generation_id",
            "source_namespace",
            "id",
        ),
        Index("idx_catalog_evidence_index_language", "generation_id", "language", "id"),
        Index("idx_catalog_evidence_index_region", "generation_id", "region", "id"),
        Index(
            "idx_catalog_evidence_index_state", "generation_id", "evidence_state", "id"
        ),
        Index(
            "idx_catalog_evidence_index_validity",
            "generation_id",
            "valid_from",
            "valid_until",
            "id",
        ),
        Index(
            "idx_catalog_evidence_retracted",
            "generation_id",
            "retracted_evidence_key",
            "id",
        ),
    )
    id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_community_evidence.id", ondelete="CASCADE"),
        primary_key=True,
    )
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    group_key: Mapped[str] = mapped_column(String(64), nullable=False)
    catalog_id: Mapped[str] = mapped_column(String(64), nullable=False)
    platform: Mapped[str] = mapped_column(String(120), nullable=False)
    provider: Mapped[str] = mapped_column(String(120), nullable=False)
    evidence_state: Mapped[str] = mapped_column(String(24), nullable=False)
    cat_provider: Mapped[bool] = mapped_column(Boolean, nullable=False)
    cat_alias: Mapped[bool] = mapped_column(Boolean, nullable=False)
    cat_region: Mapped[bool] = mapped_column(Boolean, nullable=False)
    cat_edition: Mapped[bool] = mapped_column(Boolean, nullable=False)
    cat_unknown: Mapped[bool] = mapped_column(Boolean, nullable=False)
    valid_from: Mapped[str | None] = mapped_column(String(40), nullable=True)
    valid_until: Mapped[str | None] = mapped_column(String(40), nullable=True)
    validity_unknown: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    retracted_evidence_key: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    source_namespace: Mapped[str | None] = mapped_column(String(120), nullable=True)
    source_release: Mapped[str | None] = mapped_column(String(120), nullable=True)
    review_reference_known: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    language: Mapped[str | None] = mapped_column(String(35), nullable=True)
    region: Mapped[str | None] = mapped_column(String(120), nullable=True)
    independence_key: Mapped[str | None] = mapped_column(String(64), nullable=True)


class CatalogEvidenceGroup(BaseModel):
    __tablename__ = "metadata_catalog_evidence_groups"
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    group_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    independent_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unknown_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CatalogEvidenceIndependentSource(BaseModel):
    __tablename__ = "metadata_catalog_evidence_independent_sources"
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    group_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    independence_key: Mapped[str] = mapped_column(String(64), primary_key=True)


class CatalogEvidenceReview(BaseModel):
    __tablename__ = "metadata_catalog_evidence_reviews"
    __table_args__ = (
        Index("idx_catalog_evidence_review_status", "status", "evidence_id"),
    )
    evidence_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_community_evidence.id", ondelete="CASCADE"),
        primary_key=True,
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(24), nullable=False)


class CatalogEvidenceReviewEvent(BaseModel):
    __tablename__ = "metadata_catalog_evidence_review_events"
    __table_args__ = (
        Index(
            "uq_catalog_evidence_review_revision",
            "evidence_id",
            "revision",
            unique=True,
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_community_evidence.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
