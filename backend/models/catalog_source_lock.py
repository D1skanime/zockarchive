"""Persistent serialization keys for catalog source transactions."""

from sqlalchemy import Column, String, Table

from models.base import BaseModel

catalog_source_locks = Table(
    "catalog_source_locks",
    BaseModel.metadata,
    Column("identity_digest", String(64), primary_key=True),
)
