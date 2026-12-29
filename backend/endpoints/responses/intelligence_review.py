"""Bounded response contracts for the review queue and its history."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class ReviewCaseRow(BaseModel):
    id: int
    rom_id: int
    platform_id: int
    platform_name: str
    name: str
    file_name: str
    status: str
    problem_group: str
    candidate_state: str
    priority: int
    priority_reason: str
    reserved: bool
    model_version: str | None
    last_observed_at: datetime
    observation_count: int
    revision: int


class ReviewGroup(BaseModel):
    code: str
    count: int


class ReviewCasesPage(BaseModel):
    items: list[ReviewCaseRow]
    total: int
    limit: Literal[50, 100]
    offset: int
    groups: list[ReviewGroup]
    revision: int | None
    authority_current: bool
    missing_diagnostics: int | None


class ReviewEvidence(BaseModel):
    id: int
    active: bool
    rom_id: int | None
    platform_id: int


class ReviewCandidate(BaseModel):
    provider: str
    provider_id: str
    title: str
    rank: float | None = None
    reasons: list[str] | None = None
    independent_evidence_count: int | None = None
    evidence_incomplete: bool = False
    evidence: list[ReviewEvidence] = Field(default_factory=list)


class ReviewTarget(BaseModel):
    provider: str
    provider_id: str


class ReviewCatalogVersion(BaseModel):
    generation_id: int | None
    projection_version: int
    validity_boundary: str | None


class ReviewDecision(BaseModel):
    level: Literal["exact", "suggestion", "open"] | None = None
    model_version: str | None = None
    catalog_versions: list[ReviewCatalogVersion] | None = None
    catalog_versions_truncated: bool | None = None
    index_version: int | None = None
    origin: str | None = None
    reasons: list[str] | None = None
    candidate_count: int | None = None
    ranked_candidate_count: int | None = None
    candidate_details_truncated: bool | None = None
    target: ReviewTarget | None = None
    rank_separation: float | None = None
    candidates: list[ReviewCandidate] | None = None
    diagnostic_unavailable: str | None = None
    details_unavailable: str | None = None


class ReviewHistoryItem(BaseModel):
    id: int
    operation_id: str
    observed_at: datetime
    model_version: str | None
    compacted: bool
    level: str | None
    origin: str | None
    diagnostic_unavailable: str | None
    reasons: list[str] | None


class ReviewLearningLink(BaseModel):
    id: int
    provider: str
    provider_id: str
    source_name: str
    selected_title: str | None


class ReviewProviderObservation(BaseModel):
    provider: str
    selected: bool
    invoked: bool
    outcome: str


class ReviewCaseDetail(BaseModel):
    case: ReviewCaseRow
    decision: ReviewDecision
    links: list[ReviewLearningLink]
    links_truncated: bool
    provider_observations: list[ReviewProviderObservation]
    history: list[ReviewHistoryItem]
    history_total: int
    history_limit: int
    history_offset: int


class ReviewDay(BaseModel):
    day: date
    model_version: str | None
    count: int


class ReviewDaysPage(BaseModel):
    items: list[ReviewDay]
    total: int
    limit: int
    offset: int
