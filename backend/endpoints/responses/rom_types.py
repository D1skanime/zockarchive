from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, TypedDict

from pydantic import ConfigDict, Field, field_validator

from endpoints.responses.pc_component_media import (  # noqa: F401
    OwnedCoverSelectionRequest,
    PcComponentManualSchema,
    PcComponentOwnedMediaPlacementMutationRequest,
    PcComponentOwnedMediaPlacementSchema,
)
from models.rom import (
    Rom,
    RomUserStatus,
)

from .base import BaseModel, UTCDatetime


def rom_user_schema_factory() -> RomUserSchema:
    now = datetime.now(timezone.utc)
    return RomUserSchema(
        id=-1,
        user_id=-1,
        rom_id=-1,
        created_at=now,
        updated_at=now,
        last_played=None,
        is_main_sibling=False,
        backlogged=False,
        now_playing=False,
        hidden=False,
        rating=0,
        difficulty=0,
        completion=0,
        status=None,
    )


class RomUserSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    rom_id: int
    created_at: UTCDatetime
    updated_at: UTCDatetime
    last_played: UTCDatetime | None
    is_main_sibling: bool
    backlogged: bool
    now_playing: bool
    hidden: bool
    rating: int
    difficulty: int
    completion: int
    status: RomUserStatus | None

    @classmethod
    def for_user(cls, user_id: int, db_rom: Rom) -> RomUserSchema:
        for n in db_rom.rom_users:
            if n.user_id == user_id:
                return cls.model_validate(n)

        return rom_user_schema_factory()


class TrackMetaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str | None = None
    artist: str | None = None
    album: str | None = None
    year: int | None = None
    genre: str | None = None
    track: int | None = None
    disc: int | None = None
    duration_seconds: float | None = None
    has_embedded_cover: bool = False
    cover_path: str | None = None


class SteamTextVariantSchema(BaseModel):
    source_language: str
    requested_language: str | None = None
    language_evidence: Literal["provider_slot"] | None = None
    name: str | None = None
    summary: str | None = None


class SteamMetadataSchema(BaseModel):
    app_id: int | None = None
    source: str | None = None
    developers: list[str] | None = None
    publishers: list[str] | None = None
    platforms: dict[str, bool] | None = None
    release_date: dict[str, str | bool] | None = None
    language: str | None = None
    fallback_language: str | None = None
    fallback_fields: list[str] | None = None
    fields: list[str] | None = None
    type: str | None = None
    fullgame: dict[str, int | str] | None = None
    genres: list[str] | None = None
    categories: list[str] | None = None
    dlc_ids: list[int] | None = None
    text_variants: dict[str, SteamTextVariantSchema] | None = None


class MetadataFacetOptionSchema(BaseModel):
    id: str
    label: str
    source: str


class MetadataCompanyRoleSchema(BaseModel):
    id: int | None
    name: str
    roles: list[str] = Field(default_factory=list)


class ManualMetadata(TypedDict, total=False):
    name: bool | None
    summary: bool | None
    genres: list[str] | None
    franchises: list[str] | None
    companies: list[str] | None
    game_modes: list[str] | None
    age_ratings: list[str] | None
    first_release_date: int | None
    youtube_video_id: str | None
    descriptions: dict[str, str] | None


class PcComponentMetadataSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    igdb_id: int | None
    moby_id: int | None
    sgdb_id: int | None
    launchbox_id: int | None
    steam_id: int | None
    steam_metadata: SteamMetadataSchema | None
    name: str | None
    summary: str | None
    metadata_source: str | None
    provider_metadata: dict[str, object] | None
    manual_metadata: ManualMetadata | None = None
    main_developer: str | None
    publishers: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    genre_ids: list[str] = Field(default_factory=list)
    theme_ids: list[str] = Field(default_factory=list)
    genre_options: list[MetadataFacetOptionSchema] = Field(default_factory=list)
    theme_options: list[MetadataFacetOptionSchema] = Field(default_factory=list)
    company_roles: list[MetadataCompanyRoleSchema] = Field(default_factory=list)
    pc_release_date: int | None

    @field_validator("publishers", "themes", mode="before")
    @classmethod
    def default_missing_list_fields(cls, value: list[str] | None) -> list[str]:
        return value or []


class SoundtrackTrackMetaSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    file_id: int
    file_name: str
    file_size_bytes: int
    track_meta: TrackMetaSchema | None = None


class RomMetadataSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rom_id: int
    genres: list[str]
    franchises: list[str]
    collections: list[str]
    companies: list[str]
    main_developer: str | None
    publishers: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    genre_ids: list[str] = Field(default_factory=list)
    theme_ids: list[str] = Field(default_factory=list)
    genre_options: list[MetadataFacetOptionSchema] = Field(default_factory=list)
    theme_options: list[MetadataFacetOptionSchema] = Field(default_factory=list)
    company_roles: list[MetadataCompanyRoleSchema] = Field(default_factory=list)
    game_modes: list[str]
    age_ratings: list[str]
    player_count: str
    first_release_date: int | None
    pc_release_date: int | None
    average_rating: float | None

    @field_validator("genres")
    def sort_genres(cls, v: list[str]) -> list[str]:
        return sorted(v)

    @field_validator("franchises")
    def sort_franchises(cls, v: list[str]) -> list[str]:
        return sorted(v)

    @field_validator("collections")
    def sort_collections(cls, v: list[str]) -> list[str]:
        return sorted(v)

    @field_validator("companies")
    def sort_companies(cls, v: list[str]) -> list[str]:
        return sorted(v)

    @field_validator("game_modes")
    def sort_game_modes(cls, v: list[str]) -> list[str]:
        return sorted(v)

    @field_validator("age_ratings", mode="before")
    def normalize_age_ratings(cls, v: str | list[str] | None) -> list[str]:
        if not v:
            return []

        if isinstance(v, str):
            return sorted([v])

        return sorted(v)
