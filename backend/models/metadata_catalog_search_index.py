"""Generation-scoped, resumable catalog title search projection."""

from sqlalchemy import ForeignKey, Index, Integer, LargeBinary, String, Text
from sqlalchemy.dialects.mysql import VARBINARY
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogTitleIndexBuild(BaseModel):
    """Only a complete generation index may serve text searches."""

    __tablename__ = "metadata_catalog_title_builds"
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    cursor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    pending_entry_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gram_offset: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CatalogSearchTitle(BaseModel):
    """Normalized title for exact substring checks after indexed narrowing."""

    __tablename__ = "metadata_catalog_search_titles"
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"), primary_key=True
    )
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    normalized_title: Mapped[str] = mapped_column(Text, nullable=False)


class CatalogTitleGram(BaseModel):
    """Binary grams avoid database-collation differences in candidate lookup."""

    __tablename__ = "metadata_catalog_title_grams"
    __table_args__ = (Index("idx_catalog_title_gram_entry", "entry_id"),)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    gram: Mapped[bytes] = mapped_column(
        LargeBinary(12).with_variant(VARBINARY(12), "mysql", "mariadb"),
        primary_key=True,
    )
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"), primary_key=True
    )
