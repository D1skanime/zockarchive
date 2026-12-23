from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field, field_validator, model_validator

from endpoints.responses.pc_component_media import (  # noqa: F401
    OwnedCoverSelectionRequest,
    PcComponentManualSchema,
    PcComponentOwnedMediaPlacementMutationRequest,
    PcComponentOwnedMediaPlacementSchema,
)
from models.rom import (
    DownloadCategory,
    RomArchiveMember,
    RomComponentKind,
    RomComponentLocalMediaRole,
    RomComponentOwnedMediaOrigin,
    RomComponentOwnedMediaRole,
    RomFileCategory,
    RomOwnedMediaOrigin,
    RomOwnedMediaRole,
    RomOwnedMediaState,
    RomOwnedMediaSurface,
)

from .base import BaseModel, UTCDatetime
from .rom_catalog_resolution import (
    CatalogLinkStatusSchema,
    CatalogMetadataResolutionSchema,
)
from .rom_types import PcComponentMetadataSchema, TrackMetaSchema


class RomFileSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rom_id: int
    file_name: str
    file_path: str
    file_size_bytes: int
    full_path: str
    is_top_level: bool
    created_at: UTCDatetime
    updated_at: UTCDatetime
    last_modified: UTCDatetime
    crc_hash: str | None
    md5_hash: str | None
    sha1_hash: str | None
    ra_hash: str | None
    chd_sha1_hash: str | None
    archive_members: list[RomArchiveMember] | None
    category: RomFileCategory | None
    track_meta: TrackMetaSchema | None = None

    @model_validator(mode="after")
    def default_category_for_non_nested(self) -> RomFileSchema:
        if self.category is None and self.is_top_level:
            self.category = RomFileCategory.GAME
        return self


class PcComponentManifestMemberSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    relative_path: str
    size_bytes: int
    sha256: str
    # Older clients constructed this lightweight component shape without the
    # scan projection. Detail responses always provide it for persisted members.
    download_category: DownloadCategory | None = None


class PcComponentLocalMediaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_relative_path: str
    source_sha256: str
    owned_path: str
    image_type: str
    role: RomComponentLocalMediaRole


class PcComponentOwnedMediaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: RomComponentOwnedMediaRole
    mime_type: str
    owned_path: str
    origin: RomComponentOwnedMediaOrigin
    provider: str | None
    provider_media_id: str | None
    created_at: UTCDatetime
    updated_at: UTCDatetime
    placements: list["PcComponentOwnedMediaPlacementSchema"] = Field(
        default_factory=list
    )


class PcComponentOwnedMediaCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: RomComponentOwnedMediaRole
    mime_type: str = Field(min_length=1, max_length=100)
    owned_path: str = Field(min_length=1, max_length=1000)
    origin: RomComponentOwnedMediaOrigin
    provider: str | None = Field(default=None, max_length=100)
    provider_media_id: str | None = Field(default=None, max_length=450)
    expected_version: UTCDatetime


class PcComponentOwnedMediaUpdateRequest(PcComponentOwnedMediaCreateRequest):
    pass


class RomOwnedMediaPlacementSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    media_id: int
    surface: RomOwnedMediaSurface
    position: int = Field(ge=0)


class RomOwnedMediaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    origin: RomOwnedMediaOrigin
    role: RomOwnedMediaRole
    state: RomOwnedMediaState
    display_label: str = Field(min_length=1, max_length=255)
    mime_type: str
    owned_path: str | None
    provider: str | None
    provider_media_id: str | None
    focus_x: float | None = None
    focus_y: float | None = None
    placements: list[RomOwnedMediaPlacementSchema] = Field(default_factory=list)
    created_at: UTCDatetime
    updated_at: UTCDatetime


class ProviderMediaRefreshOutcome(BaseModel):
    """A URL-free, server-classified result for one provider-media candidate."""

    role: RomOwnedMediaRole
    provider: str = Field(min_length=1, max_length=100)
    outcome: Literal[
        "added",
        "present",
        "suppressed",
        "duplicate",
        "missing_association",
        "provider_failure",
    ]
    count: int = Field(ge=1)


class RomOwnedMediaPlacementMutationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    media_id: int = Field(gt=0)
    surface: RomOwnedMediaSurface
    expected_version: UTCDatetime


class RomOwnedMediaReorderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    surface: RomOwnedMediaSurface
    media_ids: list[int] = Field(min_length=0, max_length=500)
    expected_version: UTCDatetime

    @field_validator("media_ids")
    @classmethod
    def validate_media_ids(cls, value: list[int]) -> list[int]:
        if any(media_id < 1 for media_id in value):
            raise ValueError("media ids must be positive")
        if len(value) != len(set(value)):
            raise ValueError("media ids must be unique")
        return value


class OwnedHeroFocusRequest(BaseModel):
    """Versioned complete focus point, reserved for future detector output."""

    model_config = ConfigDict(extra="forbid")

    media_id: int = Field(gt=0)
    focus_x: float | None = Field(default=None, ge=0, le=100)
    focus_y: float | None = Field(default=None, ge=0, le=100)
    expected_version: UTCDatetime

    @model_validator(mode="after")
    def validate_complete_focus_point(self) -> OwnedHeroFocusRequest:
        """A renderer must receive either both focus coordinates or neither."""
        if (self.focus_x is None) != (self.focus_y is None):
            raise ValueError("focus coordinates must both be set or both be null")
        return self


class RomLocalBackgroundAudioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file_ids: list[int] = Field(max_length=500)
    expected_version: UTCDatetime

    @field_validator("file_ids")
    @classmethod
    def validate_file_ids(cls, value: list[int]) -> list[int]:
        if any(file_id < 1 for file_id in value):
            raise ValueError("file ids must be positive")
        if len(value) != len(set(value)):
            raise ValueError("file ids must be unique")
        return value


class RomOwnedBackgroundAudioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    media_ids: list[int] = Field(max_length=500)
    expected_version: UTCDatetime

    @field_validator("media_ids")
    @classmethod
    def validate_media_ids(cls, value: list[int]) -> list[int]:
        if any(media_id < 1 for media_id in value):
            raise ValueError("media ids must be positive")
        if len(value) != len(set(value)):
            raise ValueError("media ids must be unique")
        return value


class PcComponentNoteSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    is_public: bool
    tags: list[str] | None = None
    created_at: UTCDatetime
    updated_at: UTCDatetime
    user_id: int


class PcComponentNoteCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=400)
    content: str = ""
    is_public: bool = False
    tags: list[str] | None = None
    expected_version: UTCDatetime


class PcComponentNoteUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=400)
    content: str | None = None
    is_public: bool | None = None
    tags: list[str] | None = None
    expected_version: UTCDatetime


class PcLocalMediaCandidateSchema(BaseModel):
    component_id: int
    member_id: int
    relative_path: str
    source_sha256: str
    image_type: str
    preview_url: str


class PcLocalMediaCandidatesResponse(BaseModel):
    expected_version: UTCDatetime
    candidates: list[PcLocalMediaCandidateSchema]


class PcLocalMediaSelectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    component_id: int = Field(ge=1)
    member_id: int = Field(ge=1)
    role: RomComponentLocalMediaRole
    expected_version: UTCDatetime


class PcLocalMediaSelectionResponse(BaseModel):
    expected_version: UTCDatetime
    media: PcComponentLocalMediaSchema


class PcComponentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    updated_at: UTCDatetime | None = None
    relative_path: str
    kind: RomComponentKind
    active_owned_cover_media_id: int | None = None
    manual_path: str | None = None
    manifest_members: list[PcComponentManifestMemberSchema] = Field(
        validation_alias="available_manifest_members"
    )
    component_metadata: PcComponentMetadataSchema | None = None
    catalog_resolution: CatalogMetadataResolutionSchema | None = None
    catalog_link: CatalogLinkStatusSchema | None = None
    local_media: list[PcComponentLocalMediaSchema] = Field(default_factory=list)
    owned_media: list[PcComponentOwnedMediaSchema] = Field(default_factory=list)
