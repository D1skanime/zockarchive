"""Namespace-level editorial revision for consistent package preparation."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel


class CatalogEditorialNamespaceRevision(BaseModel):
    __tablename__ = "metadata_catalog_editorial_namespace_revisions"
    namespace: Mapped[str] = mapped_column(String(120), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
