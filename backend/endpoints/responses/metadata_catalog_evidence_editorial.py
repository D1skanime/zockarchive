"""Safe, bounded community evidence editorial contracts."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CatalogEvidenceItem(BaseModel):
    id: int
    evidence_key: str
    catalog_id: str
    catalog_title: str | None
    platform: str
    provider: str
    provider_id: str | None
    source_namespace: str | None
    source_release: str | None
    review_reference_known: bool
    language: str | None
    region: str | None
    categories: list[
        Literal[
            "provider_reference",
            "alternative_title",
            "region_context",
            "edition_context",
            "unknown",
        ]
    ]
    state: str
    valid_from: str | None
    valid_until: str | None
    validity: Literal["valid", "invalid", "unknown"]
    evidence_revision: int
    review_status: str
    review_revision: int
    recorded_independent_sources: int | None
    unknown_source_records: int
    retracted_evidence_key: str | None


class CatalogEvidencePage(BaseModel):
    generation_id: int
    projection_version: int
    trust_level: Literal["local", "official"]
    state: str
    withdrawal_index_complete: bool
    unsupported_categories: list[Literal["naming_convention", "version_rule"]]
    as_of: str | None
    items: list[CatalogEvidenceItem]
    next_cursor: str | None


class CatalogEvidenceReviewWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_generation: int = Field(ge=1)
    expected_projection: int = Field(ge=0)
    expected_evidence_revision: int = Field(ge=0)
    expected_review_revision: int = Field(ge=0)
    status: Literal["in_review", "approved", "rejected", "withdrawal_requested"]
    reason: str = Field(min_length=1, max_length=1000)


class CatalogEvidenceReviewResponse(BaseModel):
    evidence_id: int
    generation_id: int
    evidence_revision: int
    review_revision: int
    status: str


class CatalogEvidenceReviewEventResponse(BaseModel):
    revision: int
    status: str
    reason: str
    actor_id: int | None
    created_at: datetime


class CatalogEvidenceReviewHistory(BaseModel):
    items: list[CatalogEvidenceReviewEventResponse]
    next_after: int | None


class CatalogEvidenceWithdrawalEvent(BaseModel):
    id: int
    generation_id: int
    generation_state: str
    release_id: str | None
    revision: int
    semantic_validated: bool
    recorded_at: datetime


class CatalogEvidenceWithdrawalHistory(BaseModel):
    scope: Literal["namespace_key_only"]
    items: list[CatalogEvidenceWithdrawalEvent]
    next_after: int | None
