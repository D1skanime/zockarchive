"""Small, bounded review-selection request and response contracts."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ReviewSelectionFilters(BaseModel):
    search: str = Field(default="", max_length=160)
    platform_id: int | None = Field(default=None, ge=1)
    start: date | None = None
    end: date | None = None
    status: (
        Literal["open", "uncertain", "conflict", "confirmed", "revoked", "recognized"]
        | None
    ) = None
    model_version: str | None = Field(default=None, max_length=64)
    group: str | None = Field(default=None, max_length=64)
    last_scan: bool = False

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.start and self.end and self.start > self.end:
            raise ValueError("Invalid date range")
        return self


class ReviewSelectionExclusions(BaseModel):
    case_ids: list[int] = Field(max_length=100)
    excluded: bool


class ReviewSelectionCreate(BaseModel):
    filters: ReviewSelectionFilters
    mode: Literal["filtered", "explicit"] = "filtered"


class ReviewSelectionInclusions(BaseModel):
    case_ids: list[int] = Field(max_length=100)


class ReviewSelectionMembership(BaseModel):
    case_id: int
    selected: bool


class ReviewSelectionPreviewItem(BaseModel):
    id: int
    name: str


class ReviewSelectionResponse(BaseModel):
    id: str
    state: str
    selected_count: int
    processed_count: int
    conflict_count: int
    missing_diagnostics: int | None
    error_code: str | None
    preview: list[ReviewSelectionPreviewItem] = Field(default_factory=list)
