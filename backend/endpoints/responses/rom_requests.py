from __future__ import annotations

from typing import NotRequired, TypedDict, get_type_hints

from pydantic import ConfigDict, Field, model_validator

from endpoints.responses.pc_component_media import (  # noqa: F401
    OwnedCoverSelectionRequest,
    PcComponentManualSchema,
    PcComponentOwnedMediaPlacementMutationRequest,
    PcComponentOwnedMediaPlacementSchema,
)
from handler.metadata.flashpoint_handler import FlashpointMetadata
from handler.metadata.gamelist_handler import GamelistMetadata
from handler.metadata.hasheous_handler import HasheousMetadata
from handler.metadata.hltb_handler import HLTBMetadata
from handler.metadata.igdb_contracts import IGDBMetadata
from handler.metadata.launchbox_handler.types import LaunchboxMetadata
from handler.metadata.moby_handler import MobyMetadata
from handler.metadata.ra_handler import RAMetadata
from handler.metadata.ss_handler import SSMetadata
from models.pc_automation import PcAutomationQueueState, PcAutomationTargetKind
from models.rom import (
    RomComponentKind,
)

from .base import BaseModel, UTCDatetime
from .rom_types import SteamMetadataSchema


class PcMetadataMediaSchema(BaseModel):
    id: str
    kind: str
    url: str


class PcMetadataCandidateSchema(BaseModel):
    id: str
    provider: str
    title: str
    provider_ids: dict[str, int | str]
    description_available: bool
    steam_metadata: SteamMetadataSchema | None = None
    media: list[PcMetadataMediaSchema]


class PcMetadataProviderResultSchema(BaseModel):
    provider: str
    available: bool
    candidates: list[PcMetadataCandidateSchema]
    reason: str | None = None


class PcMetadataCandidatesResponse(BaseModel):
    expected_version: UTCDatetime
    providers: dict[str, PcMetadataProviderResultSchema]


class ManualDescriptionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    locale: str = Field(min_length=2, max_length=35)
    description: str | None = Field(default=None, max_length=20_000)
    expected_version: UTCDatetime


class ManualDescriptionResponse(BaseModel):
    locale: str
    description: str | None
    expected_version: UTCDatetime


class PcMetadataSelectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metadata_locale: str | None = Field(default=None, max_length=32)
    candidate_id: str = Field(min_length=1)
    query: str = Field(min_length=1, max_length=200)
    selected_media_ids: list[str] = Field(default_factory=list, max_length=20)
    expected_version: UTCDatetime


class PcMetadataSelectionResponse(BaseModel):
    candidate_id: str
    expected_version: UTCDatetime


class PcComponentMetadataSelectionResponse(PcMetadataSelectionResponse):
    component_id: int


class PcAutomationQueueItemSchema(BaseModel):
    id: int
    rom_id: int
    component_id: int | None
    component_kind: RomComponentKind | None
    target_kind: PcAutomationTargetKind
    normalized_query: str
    target_title: str = Field(min_length=1, max_length=350)
    source_name: str = Field(min_length=1, max_length=700)
    source_path: str = Field(min_length=1, max_length=2000)
    main_game_label: str = Field(min_length=1, max_length=450)
    candidate_fingerprint: str
    candidate_title: str | None
    candidate_cover_url: str | None
    provider: str | None
    reason: str | None
    state: PcAutomationQueueState
    expected_queue_version: UTCDatetime
    expected_target_version: UTCDatetime


class PcAutomationQueueResponse(BaseModel):
    items: list[PcAutomationQueueItemSchema]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)


class PcAutomationReviewActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_queue_version: UTCDatetime
    expected_target_version: UTCDatetime
    candidate_fingerprint: str = Field(min_length=1, max_length=255)


class PcAutomationBatchItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    queue_id: int = Field(ge=1)
    expected_queue_version: UTCDatetime
    expected_target_version: UTCDatetime


class PcAutomationBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_kind: PcAutomationTargetKind
    candidate_fingerprint: str = Field(min_length=1, max_length=255)
    items: list[PcAutomationBatchItemRequest] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique_queue_ids(self) -> "PcAutomationBatchRequest":
        if len({item.queue_id for item in self.items}) != len(self.items):
            raise ValueError("queue ids must be unique")
        return self


class PcAutomationReviewActionResponse(BaseModel):
    item: PcAutomationQueueItemSchema


class PcAutomationBatchResponse(BaseModel):
    items: list[PcAutomationQueueItemSchema]


class UserNoteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    is_public: bool
    tags: list[str] | None = None
    created_at: UTCDatetime
    updated_at: UTCDatetime
    user_id: int
    username: str
    user_avatar_path: str = ""
    user_updated_at: UTCDatetime | None = None


RomIGDBMetadata = TypedDict(  # type: ignore[misc]
    "RomIGDBMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(IGDBMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomMobyMetadata = TypedDict(  # type: ignore[misc]
    "RomMobyMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(MobyMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomSSMetadata = TypedDict(  # type: ignore[misc]
    "RomSSMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(SSMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomRAMetadata = TypedDict(  # type: ignore[misc]
    "RomRAMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(RAMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomLaunchboxMetadata = TypedDict(  # type: ignore[misc]
    "RomLaunchboxMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(LaunchboxMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomHasheousMetadata = TypedDict(  # type: ignore[misc]
    "RomHasheousMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(HasheousMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomFlashpointMetadata = TypedDict(  # type: ignore[misc]
    "RomFlashpointMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(FlashpointMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomHLTBMetadata = TypedDict(  # type: ignore[misc]
    "RomHLTBMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(HLTBMetadata).items()},  # type: ignore[misc]
    total=False,
)
RomGamelistMetadata = TypedDict(  # type: ignore[misc]
    "RomGamelistMetadata",
    {k: NotRequired[v] for k, v in get_type_hints(GamelistMetadata).items()},  # type: ignore[misc]
    total=False,
)
