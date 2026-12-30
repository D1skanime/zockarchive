"""Recorded catalog generation changes; old unrecorded history stays unknown."""

from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogGenerationEvent(BaseModel):
    __tablename__ = "metadata_catalog_generation_events"
    __table_args__ = (
        Index("idx_catalog_generation_event_page", "generation_id", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )
    previous_generation_id: Mapped[int | None] = mapped_column(
        ForeignKey("metadata_catalog_generations.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(16), nullable=False)
