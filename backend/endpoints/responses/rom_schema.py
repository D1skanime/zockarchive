from __future__ import annotations

import re

from fastapi import Request
from pydantic import ConfigDict, Field, computed_field, field_validator

from endpoints.responses.folder_download import (
    prepare_folder_download_details,
)
from endpoints.responses.pc_component_media import (  # noqa: F401
    OwnedCoverSelectionRequest,
    PcComponentManualSchema,
    PcComponentOwnedMediaPlacementMutationRequest,
    PcComponentOwnedMediaPlacementSchema,
)
from models.rom import (
    Rom,
)

from .base import BaseModel, UTCDatetime
from .rom_media import PcComponentSchema, RomFileSchema
from .rom_requests import (
    RomFlashpointMetadata,
    RomGamelistMetadata,
    RomHasheousMetadata,
    RomHLTBMetadata,
    RomIGDBMetadata,
    RomLaunchboxMetadata,
    RomMobyMetadata,
    RomRAMetadata,
    RomSSMetadata,
)
from .rom_types import ManualMetadata, RomMetadataSchema, RomUserSchema

SORT_COMPARE_REGEX = re.compile(r"^([Tt]he|[Aa]|[Aa]nd)\\s")


class RomSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    igdb_id: int | None
    sgdb_id: int | None
    moby_id: int | None
    ss_id: int | None
    ra_id: int | None
    launchbox_id: int | None
    hasheous_id: int | None
    tgdb_id: int | None
    flashpoint_id: str | None
    hltb_id: int | None
    gamelist_id: str | None
    libretro_id: str | None
    steam_id: int | None

    platform_id: int
    platform_slug: str
    platform_fs_slug: str
    platform_custom_name: str | None
    platform_display_name: str

    fs_name: str
    fs_name_no_tags: str
    fs_name_no_ext: str
    fs_extension: str
    fs_path: str
    fs_size_bytes: int

    name: str | None
    name_sort_key: str | None
    slug: str | None
    summary: str | None

    alternative_names: list[str]
    youtube_video_id: str | None
    metadatum: RomMetadataSchema
    igdb_metadata: RomIGDBMetadata | None
    moby_metadata: RomMobyMetadata | None
    ss_metadata: RomSSMetadata | None
    launchbox_metadata: RomLaunchboxMetadata | None
    hasheous_metadata: RomHasheousMetadata | None
    flashpoint_metadata: RomFlashpointMetadata | None
    hltb_metadata: RomHLTBMetadata | None
    gamelist_metadata: RomGamelistMetadata | None
    manual_metadata: ManualMetadata | None

    path_cover_small: str | None
    path_cover_large: str | None
    url_cover: str | None

    has_manual: bool
    has_soundtrack: bool
    path_manual: str | None
    url_manual: str | None

    path_video: str | None

    is_identifying: bool = False
    is_unidentified: bool
    is_identified: bool

    revision: str | None
    regions: list[str]
    languages: list[str]
    tags: list[str]

    crc_hash: str | None
    md5_hash: str | None
    sha1_hash: str | None
    ra_hash: str | None

    has_simple_single_file: bool
    has_nested_single_file: bool
    has_multiple_files: bool
    full_path: str
    created_at: UTCDatetime
    updated_at: UTCDatetime
    missing_from_fs: bool
    has_notes: bool

    rom_user: RomUserSchema
    merged_screenshots: list[str]
    merged_ra_metadata: RomRAMetadata | None

    files: list[RomFileSchema] = Field(validation_alias="included_files")
    components: list[PcComponentSchema] = Field(
        default_factory=list, validation_alias="download_components"
    )
    sibling_roms: list[SiblingRomSchema] = Field(
        validation_alias="included_sibling_roms"
    )

    @field_validator("files")
    def sort_files(cls, v: list[RomFileSchema]) -> list[RomFileSchema]:
        return sorted(v, key=lambda x: x.file_name)

    @field_validator("sibling_roms")
    def sort_sibling_roms(cls, v: list[SiblingRomSchema]) -> list[SiblingRomSchema]:
        return sorted(v, key=lambda x: x.sort_comparator)

    @classmethod
    def populate_properties(cls, db_rom: Rom, request: Request) -> Rom:
        db_rom.rom_user = RomUserSchema.for_user(request.user.id, db_rom)  # type: ignore[assignment]
        db_rom.has_notes = any(  # type: ignore[assignment]
            note.is_public or note.user_id == request.user.id for note in db_rom.notes
        )
        return db_rom

    @classmethod
    def from_orm_with_request(cls, db_rom: Rom, _request: Request) -> RomSchema:
        prepare_folder_download_details(db_rom)
        return cls.model_validate(db_rom)

    @field_validator("alternative_names")
    def sort_alternative_names(cls, v: list[str]) -> list[str]:
        return sorted(v)


class SiblingRomSchema(BaseModel):
    id: int
    name: str | None
    fs_name_no_tags: str
    fs_name_no_ext: str
    is_main_sibling: bool

    @computed_field  # type: ignore
    @property
    def sort_comparator(self) -> str:
        return (
            SORT_COMPARE_REGEX.sub(
                "",
                self.name or self.fs_name_no_tags,
            )
            .strip()
            .lower()
        )

    @classmethod
    def from_rom(cls, rom: Rom, *, is_main_sibling: bool = False) -> SiblingRomSchema:
        return cls(
            id=rom.id,
            name=rom.name,
            fs_name_no_tags=rom.fs_name_no_tags,
            fs_name_no_ext=rom.fs_name_no_ext,
            is_main_sibling=is_main_sibling,
        )


def _visible_siblings(db_rom: Rom, request: Request) -> list[Rom]:
    """`db_rom.sibling_roms` minus any sibling hidden from the caller.

    Single-rom endpoints (detail / simple fallback) read siblings off the
    eager-loaded relationship, which bypasses the list query's hidden filter.
    """
    siblings = list(db_rom.sibling_roms)
    if not request.user.is_authenticated:
        return siblings

    from handler.auth.dependencies import get_permissions

    perms = get_permissions(request)
    return [s for s in siblings if perms.can_see_rom(s.id, s.platform_id)]
