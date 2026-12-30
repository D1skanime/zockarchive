"""Protected package preview, preparation and artifact contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PublicationConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    preview_attempt: int = Field(ge=1)
    release_id: str = Field(min_length=1, max_length=120)
    base_public_confirmed: bool
    package_mode: Literal["delta", "snapshot"] = "delta"


class WithdrawalPublicationConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    namespace: str = Field(min_length=1, max_length=120)
    generation_id: int = Field(ge=1)
    projection_version: int = Field(ge=0)
    evidence_revision: int = Field(ge=0)
    review_revision: int = Field(ge=1)
    evidence_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    release_id: str = Field(min_length=1, max_length=120)
    base_public_confirmed: bool
    idempotency_key: str = Field(min_length=36, max_length=36)


class PublicationResponse(BaseModel):
    id: str
    selection_id: str
    selection_revision: int
    preview_attempt: int
    generation_id: int
    projection_version: int
    namespace: str
    base_manifest_digest: str
    release_id: str
    release_sequence: int
    state: str
    kind: str
    evidence_id: int | None
    evidence_revision: int | None
    evidence_review_revision: int | None
    evidence_key: str | None
    processed: int
    included: int
    error_code: str | None
    created_at: datetime


class PublicationChange(BaseModel):
    field_id: int
    field_revision: int
    catalog_id: str
    field_name: str
    locale: str
    platform: str | None
    outcome: str
    valid_until: str | None
    old_value: str | None
    proposed_value: str | None


class PublicationChangePage(BaseModel):
    items: list[PublicationChange]
    next_after: int | None


class PublicationPreviewPage(PublicationChangePage):
    generation_id: int
    base_manifest_digest: str
    base_trust: str
    target_sequence: int


class PublicationShard(BaseModel):
    ordinal: int
    name: str
    size_bytes: int
    digest: str
    entry_count: int


class PublicationShardPage(BaseModel):
    items: list[PublicationShard]
    next_after: int | None


class PublicationHistoryPage(BaseModel):
    items: list[PublicationResponse]
    next_cursor: str | None
