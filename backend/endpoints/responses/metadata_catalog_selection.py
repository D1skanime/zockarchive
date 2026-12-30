"""Bounded contracts for private community editorial selections."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EditorialSelectionFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str | None = Field(default=None, max_length=255)
    field: str | None = Field(default=None, max_length=64)
    locale: str | None = Field(default=None, max_length=35)
    platform: str | None = Field(default=None, max_length=120)
    platform_missing: bool = False
    provider: str | None = Field(default=None, max_length=120)
    status: str | None = Field(default=None, max_length=24)
    missing: bool | None = None
    kind: str | None = Field(default=None, max_length=32)
    since: str | None = Field(default=None, max_length=40)
    until: str | None = Field(default=None, max_length=40)
    sort: Literal["oldest", "newest"] | None = None
    risk: Literal["potential", "unknown"] | None = None


class EditorialSelectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    namespace: str = Field(min_length=1, max_length=120)
    target: Literal["catalog", "contribution", "conflict"]
    mode: Literal["filtered", "explicit"]
    filters: EditorialSelectionFilters


class EditorialSelectionRecoveryItem(BaseModel):
    id: str
    target: Literal["catalog", "contribution", "conflict"]
    namespace: str
    state: str
    selected_count: int


class EditorialSelectionMembershipChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_ids: list[int | str] = Field(min_length=1, max_length=100)
    excluded: bool = False
    expected_revision: int = Field(ge=1)


class EditorialSelectionMembershipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_ids: list[int | str] = Field(min_length=1, max_length=100)


class EditorialSelectionMembershipItem(BaseModel):
    source_id: int | str
    selected: bool


class EditorialSelectionPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["reserve_review", "translation_assignment", "package_preview"]
    expected_revision: int = Field(ge=1)


class EditorialSelectionPreviewCounts(BaseModel):
    eligible: int
    excluded: int
    field_changes: int
    conflict_count: int | None
    individual_review_count: int | None
    samples: list[str]
    package_facts: dict[str, int] | None = None


class EditorialSelectionResponse(BaseModel):
    id: str
    namespace: str
    target: str
    mode: str
    filters: EditorialSelectionFilters
    generation_id: int
    revision: int
    state: str
    selected_count: int
    processed_count: int
    error_code: str | None
    preview_revision: int | None
    preview_attempt: int
    preview_action: str | None
    preview_counts: EditorialSelectionPreviewCounts | None
