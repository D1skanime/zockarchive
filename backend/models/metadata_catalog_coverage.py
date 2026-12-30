"""Generation-scoped, resumable editorial description coverage."""

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel
from utils.database import CustomJSON


class CatalogCoverageBuild(BaseModel):
    """Only completed builds are visible as current coverage."""

    __tablename__ = "metadata_catalog_coverage_builds"

    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        primary_key=True,
    )
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    cursor: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class CatalogCoveragePlatform(BaseModel):
    """One platform denominator and bounded exact-locale numerators."""

    __tablename__ = "metadata_catalog_coverage_platforms"
    __table_args__ = (
        Index(
            "uq_catalog_coverage_platform",
            "generation_id",
            "platform_missing",
            "platform_key",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    platform_key: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    platform_missing: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    descriptions: Mapped[dict] = mapped_column(
        CustomJSON(), nullable=False, default=dict
    )
