"""Persistent provider labels for private catalog contribution filters."""

from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogContributionProviderBuild(BaseModel):
    """A namespace is filterable only after historical fields were indexed."""

    __tablename__ = "metadata_catalog_contribution_provider_builds"
    namespace: Mapped[str] = mapped_column(String(120), primary_key=True)
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    cursor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CatalogContributionProvider(BaseModel):
    """Provider references derived from a single current draft field."""

    __tablename__ = "metadata_catalog_contribution_providers"
    __table_args__ = (
        Index("idx_catalog_contribution_provider", "provider", "field_id"),
    )
    field_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_curation_fields.id", ondelete="CASCADE"),
        primary_key=True,
    )
    provider: Mapped[str] = mapped_column(String(120), primary_key=True)
