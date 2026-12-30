"""Bounded, explicit package and generation-event history responses."""

from datetime import datetime

from pydantic import BaseModel


class CatalogPackageHistoryItem(BaseModel):
    generation_id: int
    namespace: str
    release_id: str
    release_sequence: int
    package_type: str
    state: str
    created_at: datetime
    publisher: str | None
    signature_status: str
    manifest_digest: str
    base_manifest_digest: str | None
    entry_count: int


class CatalogPackageHistoryPage(BaseModel):
    items: list[CatalogPackageHistoryItem]
    next_before_id: int | None


class CatalogGenerationEventItem(BaseModel):
    id: int
    generation_id: int
    previous_generation_id: int | None
    actor_id: int | None
    action: str
    created_at: datetime


class CatalogGenerationEventPage(BaseModel):
    items: list[CatalogGenerationEventItem]
    next_before_id: int | None
