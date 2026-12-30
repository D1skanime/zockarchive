"""Bounded public identities and commands for durable scans."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from exceptions.storage_exceptions import StorageResolutionError
from handler.filesystem.storage_resolver import normalize_relative_path

RequestKey = Annotated[
    str, Field(min_length=1, max_length=96, pattern=r"^[a-z0-9][a-z0-9_-]*$")
]
SafeCode = Annotated[str, Field(min_length=1, max_length=64, pattern=r"^[a-z0-9_:-]+$")]
PositiveId = Annotated[int, Field(strict=True, gt=0)]
# FastAPI binds URL query values as strings. Keep command payload identities
# strict, but allow the HTTP boundary to coerce a positive result filter.
QueryPositiveId = Annotated[int, Field(gt=0)]
ScanState = Literal[
    "accepted",
    "queued",
    "running",
    "stopping",
    "cancelled",
    "interrupted",
    "recovering",
    "blocked",
    "failed",
    "completed",
    "completed-with-warnings",
]
ScanExplorerOutcome = Literal[
    "all",
    "action-required",
    "unidentified",
    "failed",
    "warning",
    "completed",
    "indexed",
    "skipped",
]
ScanResultClassification = Literal[
    "unidentified", "failed", "warning", "completed", "indexed", "skipped"
]


class StrictContract(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class ScanOperationResultQuery(StrictContract):
    """Bounded, server-owned selection of a scan operation result page."""

    include_items: bool = False
    offset: int = Field(default=0, ge=0, le=1000000)
    limit: int = Field(default=50, ge=1, le=100)
    search: str | None = Field(default=None, max_length=120)
    platform_id: QueryPositiveId | None = None
    outcome: ScanExplorerOutcome = "all"

    @field_validator("search")
    @classmethod
    def normalize_search(cls, value):
        if value is None:
            return None
        normalized = " ".join(value.split()).casefold()
        return normalized or None


class ScanOperationPlatform(StrictContract):
    id: PositiveId
    name: Annotated[str, Field(min_length=1, max_length=400)]


class ScanOperationTotals(StrictContract):
    total: int = Field(ge=0)
    indexed: int = Field(ge=0)
    completed: int = Field(ge=0)
    warning: int = Field(ge=0)
    failed: int = Field(ge=0)
    skipped: int = Field(ge=0)
    unidentified: int = Field(ge=0)
    action_required: int = Field(ge=0)


class CollectionPromotionRequest(StrictContract):
    parent_rom_id: PositiveId
    mapping_id: PositiveId
    expected_revision: PositiveId
    parent_relative_path: Annotated[
        str, Field(strict=True, min_length=1, max_length=700)
    ]
    selected_child_relative_path: Annotated[
        str, Field(strict=True, min_length=1, max_length=700)
    ]

    @field_validator("parent_relative_path", "selected_child_relative_path")
    @classmethod
    def safe_path(cls, value):
        try:
            return normalize_relative_path(value)
        except StorageResolutionError:
            raise ValueError("invalid_collection_path") from None


class FolderInventorySnapshot(StrictContract):
    run_id: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    generation: PositiveId


class ScanOperationRequest(StrictContract):
    request_key: RequestKey
    collection_promotion: CollectionPromotionRequest | None = None
    platforms: list[PositiveId] = Field(default_factory=list, max_length=256)
    platform_fs_slugs: list[Annotated[str, Field(min_length=1, max_length=100)]] = (
        Field(default_factory=list, max_length=256)
    )
    filesystem_scope_paths: dict[str, str] = Field(default_factory=dict, max_length=256)
    folder_inventory_snapshots: dict[str, FolderInventorySnapshot] = Field(
        default_factory=dict, max_length=256
    )
    type: Literal[
        "new_platforms", "quick", "update", "unmatched", "complete", "hashes"
    ] = "quick"
    roms_ids: list[PositiveId] = Field(default_factory=list, max_length=1000)
    apis: list[
        Annotated[str, Field(min_length=1, max_length=32, pattern=r"^[a-z0-9_]+$")]
    ] = Field(default_factory=list, max_length=24)
    launchbox_remote_enabled: bool = True
    playmatch_enabled: bool = True
    metadata_locale: (
        Annotated[str, Field(max_length=16, pattern=r"^[a-zA-Z_-]+$")] | None
    ) = None
    metadata_only: bool = False
    media_only: bool = False

    @field_validator("filesystem_scope_paths")
    @classmethod
    def safe_paths(cls, paths):
        try:
            return {key: normalize_relative_path(value) for key, value in paths.items()}
        except StorageResolutionError:
            raise ValueError("invalid_relative_scope") from None

    @field_validator("folder_inventory_snapshots")
    @classmethod
    def safe_snapshot_mapping_ids(cls, snapshots):
        if any(
            not key.isascii()
            or not key.isdigit()
            or str(int(key)) != key
            or int(key) < 1
            for key in snapshots
        ):
            raise ValueError("invalid_snapshot_mapping")
        return snapshots

    @model_validator(mode="after")
    def compatible_policies(self):
        if self.metadata_only and self.media_only:
            raise ValueError("incompatible_scan_policies")
        return self


class ScanOperationMutationRequest(StrictContract):
    request_key: RequestKey
    expected_version: int = Field(ge=1, strict=True)
    item_ids: list[PositiveId] = Field(default_factory=list, max_length=100)


class ScanInventoryFacts(StrictContract):
    rom_id: PositiveId
    inventory_state: Literal["unchanged", "changed", "refresh_required", "incomplete"]
    inventory_reason: SafeCode | None = None
    identified_windows: bool | None = Field(default=None, strict=True)
    existing_game: bool = Field(strict=True)
    retry_eligible: bool | None = Field(default=None, strict=True)
    retry_state: Literal[
        "not_scheduled",
        "cooldown",
        "due",
        "budget_deferred",
        "configuration_blocked",
        "baseline_required",
        "not_selected",
        "explicit",
        "initial",
    ] = "not_scheduled"
    next_eligible_at: datetime | None = None
    is_identifying: Literal[False] = False


class ScanProviderFacts(StrictContract):
    state: Literal["no_request", "cached", "matched", "no_match", "failed", "requested"]
    invoked: bool = Field(strict=True)
    requests: int = Field(strict=True, ge=0, le=2147483647)
    cached: bool | None = Field(default=None, strict=True)
    is_identifying: Literal[False] = False


class ScanDecisionTarget(StrictContract):
    provider: Annotated[
        str, Field(min_length=1, max_length=32, pattern=r"^[a-z0-9_]+$")
    ]
    provider_id: Annotated[
        str,
        Field(min_length=1, max_length=255, pattern=r"^[A-Za-z0-9._:-]+$"),
    ]


class ScanDecisionAttributionFacts(StrictContract):
    """Data-minimized decision evidence for one attempted provider result."""

    decision_origin: Literal["ordinary", "personal", "community"]
    open_reason: SafeCode | None = None
    selected_target: ScanDecisionTarget | None = None


class ScanMediaPublicationFacts(StrictContract):
    """Actual bounded media publication state, distinct from provider matching."""

    state: Literal["not_attempted", "published", "failed"]
    outcome_codes: list[SafeCode] = Field(default_factory=list, max_length=12)


class ScanOperationItemResult(StrictContract):
    id: int
    target_key: RequestKey
    mapping_id: PositiveId
    expected_revision: PositiveId
    relative_path: str = Field(max_length=700)
    provider: str = Field(max_length=32)
    outcome: Literal["indexed", "completed", "warning", "failed", "skipped"]
    result: ScanResultClassification = "completed"
    cause_code: SafeCode | None = None
    attempt_id: str
    platform: ScanOperationPlatform | None = None
    inventory: ScanInventoryFacts | None = None
    provider_execution: ScanProviderFacts | None = None
    decision_attribution: ScanDecisionAttributionFacts | None = None
    media_publication: ScanMediaPublicationFacts | None = None

    @field_validator("relative_path")
    @classmethod
    def safe_relative_path(cls, value):
        try:
            return normalize_relative_path(value)
        except StorageResolutionError:
            raise ValueError("invalid_item_path") from None


class ScanOperationSnapshot(StrictContract):
    id: str
    request_key: RequestKey
    job_id: str
    attempt_id: str | None
    version: int
    state: ScanState
    scan_stats: dict[str, int] = Field(default_factory=dict, max_length=32)
    cause_code: SafeCode | None = None
    next_action: SafeCode | None = None
    intentional_cancel: bool
    dispatch_pending: bool
    items: list[ScanOperationItemResult] = Field(default_factory=list, max_length=100)
    items_offset: int = 0
    items_total: int = 0
    query: ScanOperationResultQuery = Field(default_factory=ScanOperationResultQuery)
    totals: ScanOperationTotals = Field(
        default_factory=lambda: ScanOperationTotals(
            total=0,
            indexed=0,
            completed=0,
            warning=0,
            failed=0,
            skipped=0,
            unidentified=0,
            action_required=0,
        )
    )
    platforms: list[ScanOperationPlatform] = Field(default_factory=list, max_length=256)
    actionable_count: int = Field(default=0, ge=0)
    actionable_samples: list[ScanOperationItemResult] = Field(
        default_factory=list, max_length=3
    )
    active_platform: ScanOperationPlatform | None = None
    queue_status: str | None = Field(default=None, max_length=32)
    queue_condition: Literal["available", "expired", "unavailable", "pending"] = (
        "pending"
    )
    created_at: datetime
    updated_at: datetime
