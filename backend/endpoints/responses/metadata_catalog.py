"""HTTP contracts for the installation-local metadata catalog operator flow."""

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
