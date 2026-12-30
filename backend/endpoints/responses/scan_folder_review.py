"""Private inventory and structural review contracts."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field

from endpoints.responses.scan_operations import PositiveId, RequestKey, StrictContract

SnapshotId = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Fingerprint = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class FolderReviewCase(StrictContract):
    work_id: int
    relative_path: str
    reason: str
    fingerprint: Fingerprint
    entries: int
    has_directories: bool
    defer_allowed: bool
    decision_id: int | None = None
    decision: str | None = None
    affected_cases: list[int]
    affected_cases_truncated: bool
    identity_conflicts: str = "not_evaluated"
    region_conflicts: str = "not_evaluated"


class FolderReviewInventory(StrictContract):
    run_id: SnapshotId
    generation: int
    expires_at: datetime
    mapping_id: int
    mapping_revision: int
    scope: str
    selected_file: str | None
    status: str
    complete: bool
    entry_count: int
    work_phase: str | None = None
    validated_directories: int | None = None
    validation_directories: int | None = None
    cases: list[FolderReviewCase]
    next_case: int | None
    candidates: list[dict]
    candidate_continuation: tuple[int, int] | None
    pending_reason: str


class FolderDecisionRequest(StrictContract):
    mapping_id: PositiveId
    revision: PositiveId
    run_id: SnapshotId
    generation: PositiveId
    work_id: PositiveId
    fingerprint: Fingerprint
    request_key: RequestKey
    decision: Literal["collection", "single_game", "later"]


class FolderRevokeRequest(StrictContract):
    mapping_id: PositiveId
    revision: PositiveId
    run_id: SnapshotId
    generation: PositiveId
    work_id: PositiveId
    fingerprint: Fingerprint
    request_key: RequestKey


class FolderDecisionResult(StrictContract):
    """Repeat the identical request while outcome is pending."""

    decision_id: int | None
    outcome: str
