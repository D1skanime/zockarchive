"""Audited individual decisions on proposed provider identifiers."""

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogIdentifierContributionDecision(BaseModel):
    __tablename__ = "metadata_catalog_identifier_contribution_decisions"
    __table_args__ = (
        Index(
            "uq_catalog_identifier_contribution_revision",
            "field_id",
            "revision",
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    field_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_curation_fields.id", ondelete="CASCADE"),
        nullable=False,
    )
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    provider_group_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    provider_group_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    identity_group_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    identity_group_revision: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
