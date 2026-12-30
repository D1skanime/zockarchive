"""HTTP contracts for the installation-local metadata catalog operator flow."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CatalogGenerationResponse(BaseModel):
    id: int
    state: str
    entry_count: int
    manifest_digest: str
    namespace: str
    trust_level: str
    source_label: str


class CatalogPackageImport(BaseModel):
    """Transport-only manual package input, with no client filesystem paths."""

    model_config = ConfigDict(extra="forbid")

    manifest: str = Field(min_length=2, max_length=1_048_576)
    shards: dict[str, str] = Field(min_length=1, max_length=1000)
    source_label: str = Field(min_length=1, max_length=400)
    trust_level: Literal["local", "official"]
    signature: str | None = Field(default=None, max_length=200)


class CatalogImportJobResponse(BaseModel):
    job_id: str
    state: str
    generation_id: int | None = None
    error: str | None = None


class CatalogCurationStatusResponse(BaseModel):
    """Expose whether this installation intentionally enables local curation."""

    enabled: bool
    can_curate: bool
    owner_restricted: bool
    can_publish: bool


class CatalogLinkDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: str = Field(min_length=1, max_length=120)
    catalog_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    rom_id: int | None = None
    component_id: int | None = None
    state: str = Field(pattern=r"^(accepted|rejected|inactive)$")


class CatalogDraftCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: str = Field(min_length=1, max_length=120)
    rom_id: int | None = None
    component_id: int | None = None
    source_label: str = Field(min_length=1, max_length=400)


class CatalogDraftFieldWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str = Field(min_length=1, max_length=64)
    locale: str = Field(default="", max_length=35)
    value: str = Field(min_length=1, max_length=20_000)
    provenance: dict[str, str] = Field(default_factory=dict)
    rights_confirmed: bool = False
    public_context_confirmed: bool = False
    expected_revision: int | None = Field(default=None, ge=0)


class CatalogDraftResponse(BaseModel):
    id: int
    namespace: str
    catalog_id: str
    status: str
    source_label: str
    exportable_fields: int


class CatalogDraftFieldResponse(BaseModel):
    field: str
    locale: str
    value: str
    provenance: dict[str, str]
    rights_confirmed: bool
    public_context_confirmed: bool
    revision: int
    review_status: str


class CatalogDraftPreviewResponse(CatalogDraftResponse):
    fields: list[CatalogDraftFieldResponse]


class CatalogDraftProposalFieldResponse(BaseModel):
    """One private, reviewable value derived from confirmed local evidence."""

    field: str
    locale: str
    value: str
    provenance: dict[str, str]


class CatalogDraftProposalResponse(BaseModel):
    fields: list[CatalogDraftProposalFieldResponse]


class CatalogCommunityEvidenceResponse(BaseModel):
    """Bounded operator review data for one imported evidence record."""

    evidence_key: str
    catalog_id: str
    provider_namespace: str
    provider_id: str
    original_title: str
    state: str
    withdrawn: bool


class CatalogExportResponse(BaseModel):
    """Small local export envelope, with manifest and named JSONL shard text."""

    manifest: str
    shards: dict[str, str]


class CatalogSearchItem(BaseModel):
    catalog_id: str
    revision: int
    title: str
    platform: str | None
    identifier_count: int
    description_count: int


class CatalogSearchResponse(BaseModel):
    generation_id: int | None
    projection_version: int | None
    items: list[CatalogSearchItem]
    next_cursor: str | None


class CatalogCoverageItem(BaseModel):
    platform: str | None
    total: int
    descriptions: dict[str, int]


class CatalogCoverageResponse(BaseModel):
    generation_id: int | None
    state: str
    processed: int
    updated_at: datetime | None
    items: list[CatalogCoverageItem]
    next_after_id: int | None


class CatalogTitleIndexResponse(BaseModel):
    generation_id: int | None
    state: str
    processed: int
    updated_at: datetime | None


class CatalogProviderIndexResponse(BaseModel):
    state: str
    processed: int
    updated_at: datetime | None


class CatalogIdentityConflictItem(BaseModel):
    id: str
    kind: str
    provider: str
    platform: str | None
    provider_value: str | None
    catalog_id: str | None
    member_count: int
    revision: int
    review_status: str
    observed_at: datetime
    risk: str


class CatalogIdentityConflictPage(BaseModel):
    generation_id: int | None
    state: str
    items: list[CatalogIdentityConflictItem]
    next_cursor: str | None


class CatalogIdentityConflictMemberResponse(BaseModel):
    catalog_id: str
    provider_value: str


class CatalogIdentityConflictDetail(BaseModel):
    group: CatalogIdentityConflictItem
    generation_id: int
    items: list[CatalogIdentityConflictMemberResponse]
    next_after: str | None


class CatalogIdentityConflictReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    outcome: Literal["confirmed", "not_conflict"]
    rationale: str = Field(min_length=1, max_length=1000)


class CatalogIdentityConflictDecisionResponse(BaseModel):
    revision: int
    actor_id: int | None
    outcome: str
    rationale: str
    created_at: datetime


class CatalogIdentityConflictDecisionPage(BaseModel):
    items: list[CatalogIdentityConflictDecisionResponse]
    next_after_revision: int | None


class CatalogConflictOverviewItem(BaseModel):
    source: Literal["evidence", "identity", "contribution"]
    id: str
    kind: str
    catalog_id: str | None
    provider: str | None
    platform: str | None
    provider_value: str | None
    member_count: int | None
    revision: int
    review_status: str
    observed_at: datetime
    risk: Literal["potential", "unknown"]
    risk_basis: Literal[
        "confirmed_identity", "recorded_description_current_base", "unverified_effect"
    ]
    priority: int
    reason: str | None
    base_generation_id: int | None


class CatalogConflictOverviewPage(BaseModel):
    generation_id: int | None
    state: str
    items: list[CatalogConflictOverviewItem]
    next_cursor: str | None


class CatalogContributionItem(BaseModel):
    id: int
    draft_id: int
    catalog_id: str
    field: str
    locale: str
    revision: int
    review_status: str
    rights_confirmed: bool
    created_at: datetime
    updated_at: datetime
    source_label: str
    title: str | None
    platform: str | None


class CatalogContributionPage(BaseModel):
    items: list[CatalogContributionItem]
    next_cursor: str | None


class CatalogContributionDetail(BaseModel):
    id: int
    draft_id: int
    catalog_id: str
    namespace: str
    generation_id: int | None
    field: str
    locale: str
    revision: int
    review_status: str
    rights_confirmed: bool
    public_context_confirmed: bool
    provenance: dict[str, str]
    current_value: str | None
    proposed_value: str | None
    comparison_available: bool


class CatalogIdentifierDecisionSummary(BaseModel):
    generation_id: int
    provider_group_id: str | None
    provider_group_revision: int | None
    identity_group_id: str | None
    identity_group_revision: int | None


class CatalogContributionEvent(BaseModel):
    revision: int
    action: str
    actor_id: int | None
    created_at: datetime
    previous_review_status: str | None
    previous_public_context_confirmed: bool | None = None
    identifier_decision: CatalogIdentifierDecisionSummary | None = None
    reason: str | None


class CatalogContributionHistory(BaseModel):
    items: list[CatalogContributionEvent]
    next_after_revision: int | None


class CatalogIdentityEvent(CatalogContributionEvent):
    field_name: str
    locale: str


class CatalogIdentityHistory(BaseModel):
    items: list[CatalogIdentityEvent]
    next_after_id: int | None


class CatalogIdentifierMember(BaseModel):
    catalog_id: str
    provider_value: str


class CatalogIdentifierGroupCheck(BaseModel):
    kind: str
    group_id: str | None
    revision: int | None
    member_count: int
    conflict: bool
    has_more: bool
    members: list[CatalogIdentifierMember]


class CatalogIdentifierContributionCheck(BaseModel):
    generation_id: int
    field_revision: int
    provider: str
    provider_value: str
    platform: str | None
    context: str
    groups: list[CatalogIdentifierGroupCheck]


class CatalogIdentifierMemberPage(BaseModel):
    items: list[CatalogIdentifierMember]
    next_after: str | None


class CatalogIdentifierReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    generation_id: int = Field(ge=1)
    provider_group_id: str | None = Field(max_length=64)
    provider_group_revision: int | None = Field(ge=1)
    identity_group_id: str | None = Field(max_length=64)
    identity_group_revision: int | None = Field(ge=1)
    rationale: str = Field(min_length=1, max_length=1000)


class CatalogContributionReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    identifier_review: CatalogIdentifierReviewInput | None = None
    action: Literal[
        "start_review",
        "approve",
        "request_changes",
        "reject",
        "withdraw",
        "mark_conflict",
        "resolve_conflict",
    ]
    reason: str | None = Field(default=None, max_length=1000)


class CatalogContributionReviewResult(BaseModel):
    id: int
    revision: int
    review_status: str


class CatalogDetailIdentifier(BaseModel):
    namespace: str
    value: str
    platform: str | None


class CatalogIdentifierPage(BaseModel):
    generation_id: int
    items: list[CatalogDetailIdentifier]
    next_after_id: int | None


class CatalogEntryDetail(BaseModel):
    catalog_id: str
    revision: int
    title: str
    kind: str
    platform: str | None
    generation_id: int
    projection_version: int
    source_label: str
    trust_level: str
    identifiers: list[CatalogDetailIdentifier]
    identifiers_truncated: bool


class CatalogTextItem(BaseModel):
    field: str
    locale: str
    value: str
    provenance: dict[str, str]


class CatalogTextPage(BaseModel):
    generation_id: int
    items: list[CatalogTextItem]
    next_after_id: int | None


class CatalogConflictItem(BaseModel):
    id: int
    catalog_id: str
    evidence_key: str
    platform: str
    provider: str
    provider_id: str
    reason: str | None
    revision: int
    observed_at: datetime
    risk: Literal["unknown"]


class CatalogConflictPage(BaseModel):
    generation_id: int | None
    items: list[CatalogConflictItem]
    next_cursor: str | None
