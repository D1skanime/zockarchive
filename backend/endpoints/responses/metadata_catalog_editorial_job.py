"""Bounded results and progress for community editorial jobs."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EditorialJobConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    preview_attempt: int = Field(ge=1)


class EditorialJobResponse(BaseModel):
    id: str
    selection_id: str
    action: str
    state: str
    total_count: int
    processed_count: int
    validation_processed: int
    applied_count: int
    conflict_count: int
    excluded_count: int
    undo_processed: int
    undo_conflicts: int
    error_code: str | None
    created_at: datetime


class EditorialJobPage(BaseModel):
    items: list[EditorialJobResponse]
    next_after: str | None


class EditorialJobResultItem(BaseModel):
    source_key: str
    source_label: str
    expected_revision: int
    outcome: str
    reason: str | None
    undo_outcome: str | None


class EditorialJobResultPage(BaseModel):
    items: list[EditorialJobResultItem]
    next_after: str | None


class EditorialJobEventItem(BaseModel):
    id: int
    actor_id: int | None
    action: str
    created_at: datetime


class EditorialJobEventPage(BaseModel):
    items: list[EditorialJobEventItem]
    next_after_id: int | None
