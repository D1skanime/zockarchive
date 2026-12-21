from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import TypedDict

from fastapi import Request
from pydantic import Field, field_validator

from endpoints.responses.assets import (
    SaveSchema,
    ScreenshotSchema,
    StateSchema,
    UserSaveSchema,
    UserScreenshotSchema,
    UserStateSchema,
)
from endpoints.responses.cover_media import OriginalCoverSourceSchema
from endpoints.responses.folder_download import (
    FolderDownloadCapabilitySchema,
    PreparedDownloadSelectionSchema,
    prepare_download_components,
    prepare_folder_download_details,
)
from endpoints.responses.pc_component_media import (  # noqa: F401
    OwnedCoverSelectionRequest,
    PcComponentManualSchema,
    PcComponentOwnedMediaPlacementMutationRequest,
    PcComponentOwnedMediaPlacementSchema,
)
from models.collection import Collection, SmartCollection
from models.rom import (
    Rom,
    RomFile,
    RomOwnedMediaRole,
    RomOwnedMediaState,
)

from .base import BaseModel
from .rom_media import (
    PcComponentSchema,
    ProviderMediaRefreshOutcome,
    RomOwnedMediaPlacementSchema,
    RomOwnedMediaSchema,
)
from .rom_requests import UserNoteSchema
from .rom_schema import RomSchema, SiblingRomSchema, _visible_siblings
from .rom_types import (
    SteamMetadataSchema,
    rom_user_schema_factory,
)


class SimpleRomSchema(RomSchema):
    screenshot_path: str | None = None

    @staticmethod
    def _active_owned_cover_content_url(db_rom: Rom) -> str | None:
        """Return the selected, readable owned cover without exposing its path."""
        selected_id = db_rom.active_owned_cover_media_id
        if selected_id is None:
            return None
        selected = next(
            (
                media
                for media in db_rom.owned_media
                if media.id == selected_id
                and media.role is RomOwnedMediaRole.COVER
                and media.state is RomOwnedMediaState.ACTIVE
                and media.owned_path
            ),
            None,
        )
        return (
            f"/api/roms/{db_rom.id}/media/{selected.id}/content"
            if selected is not None
            else None
        )

    @classmethod
    def from_orm_with_request(
        cls,
        db_rom: Rom,
        request: Request,
        files: Sequence[RomFile] | None = None,
        siblings: Sequence[tuple[Rom, bool]] | None = None,
        screenshot_path: str | None = None,
    ) -> SimpleRomSchema:
        db_rom = cls.populate_properties(db_rom, request)
        prepare_download_components(db_rom)
        db_rom.screenshot_path = screenshot_path  # type: ignore[assignment]

        # `None` uses eager-loaded relationships; explicit empty lists remain valid.
        if files is None:
            files = db_rom.files
        if siblings is None:
            user_id = request.user.id
            siblings = [
                (
                    s,
                    any(
                        ru.user_id == user_id and ru.is_main_sibling
                        for ru in s.rom_users
                    ),
                )
                for s in _visible_siblings(db_rom, request)
            ]

        db_rom.included_files = list(files)  # type: ignore[assignment]
        db_rom.included_sibling_roms = [  # type: ignore[assignment]
            SiblingRomSchema.from_rom(s, is_main_sibling=is_main)
            for s, is_main in siblings
        ]
        return cls.model_validate(db_rom)

    @classmethod
    def from_orm_with_factory(cls, db_rom: Rom) -> SimpleRomSchema:
        prepare_download_components(db_rom)
        db_rom.rom_user = rom_user_schema_factory()  # type: ignore[assignment]
        db_rom.included_files = []  # type: ignore[assignment]
        db_rom.included_sibling_roms = []  # type: ignore[assignment]
        db_rom.has_notes = False  # type: ignore[assignment]
        db_rom.screenshot_path = None  # type: ignore[assignment]
        response = cls.model_validate(db_rom)
        active_cover_url = cls._active_owned_cover_content_url(db_rom)
        # Scan sockets use this lightweight factory. Keep the selected cover
        # behind its permission-checked content route, rather than leaking an
        # owned storage path or falling back to a stale legacy thumbnail.
        if active_cover_url is None:
            return response
        return response.model_copy(
            update={
                "path_cover_large": None,
                "path_cover_small": None,
                "url_cover": active_cover_url,
            }
        )


class UserCollectionSchema(BaseModel):
    id: int
    name: str
    is_smart: bool = False

    @classmethod
    def for_user(
        cls, user_id: int, collections: list[Collection]
    ) -> list["UserCollectionSchema"]:
        return [
            UserCollectionSchema(
                id=c.id,
                name=c.name,
            )
            for c in collections
            if c.user_id == user_id or c.is_public
        ]

    @classmethod
    def from_smart_collections(
        cls, smart_collections: Sequence[SmartCollection]
    ) -> list["UserCollectionSchema"]:
        # get_smart_collections_for_rom, so this is a plain mapping (see #3934).
        return [
            UserCollectionSchema(
                id=c.id,
                name=c.name,
                is_smart=True,
            )
            for c in smart_collections
        ]


class CatalogDescriptionResolutionSchema(BaseModel):
    """Read-only description projection with source and locale provenance."""

    text: str | None
    source: str
    requested_locale: str
    resolved_locale: str | None
    catalog_revision: int | None


class CatalogMetadataResolutionSchema(BaseModel):
    """Effective catalog-aware values without exposing package or provider payloads."""

    title: str | None
    title_source: str
    description: CatalogDescriptionResolutionSchema
    namespace: str | None
    catalog_id: str | None


class DetailedRomSchema(RomSchema, OriginalCoverSourceSchema):
    components: list[PcComponentSchema] = Field(
        default_factory=list, validation_alias="download_components"
    )
    folder_download: FolderDownloadCapabilitySchema | None = None
    download_selection: PreparedDownloadSelectionSchema | None = None
    steam_metadata: SteamMetadataSchema | None
    user_saves: list[SaveSchema]
    user_states: list[StateSchema]
    all_user_saves: list[UserSaveSchema]
    all_user_states: list[UserStateSchema]
    user_screenshots: list[ScreenshotSchema]
    all_user_screenshots: list[UserScreenshotSchema]
    user_collections: list[UserCollectionSchema]
    all_user_notes: list[UserNoteSchema]
    owned_media: list[RomOwnedMediaSchema] = Field(default_factory=list)
    active_owned_cover_media_id: int | None = None
    active_owned_logo_media_id: int | None = None
    active_owned_logo_content_url: str | None = None
    active_owned_hero_media_id: int | None = None
    active_owned_hero_content_url: str | None = None
    owned_media_placements: list[RomOwnedMediaPlacementSchema] = Field(
        default_factory=list
    )
    local_background_audio_file_ids: list[int] = Field(default_factory=list)
    owned_background_audio_media_ids: list[int] = Field(default_factory=list)
    catalog_resolution: CatalogMetadataResolutionSchema | None = None

    @classmethod
    def from_orm_with_request(
        cls,
        db_rom: Rom,
        request: Request,
        metadata_locale: str | None = None,
    ) -> DetailedRomSchema:
        user_id = request.user.id
        db_rom = cls.populate_properties(db_rom, request)

        prepare_folder_download_details(db_rom)

        sorted_siblings = sorted(
            (
                SiblingRomSchema.from_rom(
                    s,
                    is_main_sibling=any(
                        ru.user_id == user_id and ru.is_main_sibling
                        for ru in s.rom_users
                    ),
                )
                for s in _visible_siblings(db_rom, request)
            ),
            key=lambda x: x.sort_comparator,
        )
        db_rom.included_sibling_roms = sorted_siblings  # type: ignore[assignment]
        db_rom.included_files = sorted(db_rom.files, key=lambda x: x.file_name)  # type: ignore[assignment]
        db_rom.components = sorted(  # type: ignore[assignment]
            db_rom.components,
            key=lambda component: component.relative_path,
        )

        db_rom.user_saves = [  # type: ignore[assignment]
            SaveSchema.model_validate(s) for s in db_rom.saves if s.user_id == user_id
        ]
        db_rom.user_states = [  # type: ignore[assignment]
            StateSchema.model_validate(s) for s in db_rom.states if s.user_id == user_id
        ]
        db_rom.user_screenshots = [  # type: ignore[assignment]
            ScreenshotSchema.model_validate(s)
            for s in db_rom.screenshots
            if s.user_id == user_id
        ]
        from handler.database import db_collection_handler

        # Standard collections come off the already-loaded join relationship;
        # smart collections have no reverse join, so match them by their cached
        # rom-id membership at the SQL layer (see #3934).
        db_rom.user_collections = [  # type: ignore[assignment]
            *UserCollectionSchema.for_user(user_id, db_rom.collections),
            *UserCollectionSchema.from_smart_collections(
                db_collection_handler.get_smart_collections_for_rom(
                    rom_id=db_rom.id, user_id=user_id
                )
            ),
        ]

        # Load notes separately using the database handler to avoid lazy loading issues
        from handler.database import db_rom_handler

        notes = db_rom_handler.get_rom_notes(rom_id=db_rom.id, user_id=user_id)

        all_notes = []
        for note in notes:
            note_dict = {
                "id": note.id,
                "title": note.title,
                "content": note.content,
                "is_public": note.is_public,
                "tags": note.tags,
                "created_at": note.created_at,
                "updated_at": note.updated_at,
                "user_id": note.user_id,
                "username": note.user.username,
                "user_avatar_path": note.user.avatar_path,
                "user_updated_at": note.user.updated_at,
            }
            all_notes.append(UserNoteSchema.model_validate(note_dict))

        all_notes.sort(key=lambda x: x.updated_at, reverse=True)
        db_rom.all_user_notes = all_notes  # type: ignore[assignment]

        # Gallery screenshots visible to this user: own (public + private) plus
        # other users' public ones. Mirrors the notes flow above. Excludes the
        # auto-captured save/state thumbnails (is_gallery == False).
        from handler.database import db_screenshot_handler

        gallery_screenshots = db_screenshot_handler.get_rom_gallery_screenshots(
            rom_id=db_rom.id, user_id=user_id
        )
        db_rom.all_user_screenshots = [  # type: ignore[assignment]
            UserScreenshotSchema.model_validate(
                {
                    **{
                        field: getattr(s, field)
                        for field in ScreenshotSchema.model_fields
                    },
                    "username": s.user.username,
                    "user_avatar_path": s.user.avatar_path,
                    "user_updated_at": s.user.updated_at,
                }
            )
            for s in gallery_screenshots
        ]

        # Saves/states visible to this user: own (public + private) plus other
        # users' public ones. Mirrors the screenshots flow above.
        from handler.database import db_save_handler, db_state_handler

        # SaveSchema.model_validate handles the lazy `device_syncs` relationship
        # (skips it when unloaded); reuse it rather than getattr-ing raw fields.
        shared_saves = db_save_handler.get_rom_shared_saves(
            rom_id=db_rom.id, user_id=user_id
        )
        db_rom.all_user_saves = [  # type: ignore[assignment]
            UserSaveSchema.model_validate(
                {
                    **SaveSchema.model_validate(s).model_dump(),
                    "username": s.user.username,
                    "user_avatar_path": s.user.avatar_path,
                    "user_updated_at": s.user.updated_at,
                }
            )
            for s in shared_saves
        ]

        shared_states = db_state_handler.get_rom_shared_states(
            rom_id=db_rom.id, user_id=user_id
        )
        db_rom.all_user_states = [  # type: ignore[assignment]
            UserStateSchema.model_validate(
                {
                    **StateSchema.model_validate(s).model_dump(),
                    "username": s.user.username,
                    "user_avatar_path": s.user.avatar_path,
                    "user_updated_at": s.user.updated_at,
                }
            )
            for s in shared_states
        ]

        from handler.database import db_metadata_catalog_handler
        from handler.metadata.metadata_locale import effective_metadata_locale

        resolution = db_metadata_catalog_handler.resolve_rom_metadata(
            db_rom,
            requested_locale=effective_metadata_locale(metadata_locale),
        )
        response = cls.model_validate(db_rom).model_copy(
            update={
                "catalog_resolution": CatalogMetadataResolutionSchema(
                    title=(
                        resolution.title if isinstance(resolution.title, str) else None
                    ),
                    title_source=resolution.title_source,
                    description=CatalogDescriptionResolutionSchema(
                        text=resolution.description.text,
                        source=resolution.description.source,
                        requested_locale=resolution.description.requested_locale,
                        resolved_locale=resolution.description.resolved_locale,
                        catalog_revision=resolution.description.catalog_revision,
                    ),
                    namespace=resolution.namespace,
                    catalog_id=resolution.catalog_id,
                )
            }
        )
        selected_id = db_rom.active_owned_logo_media_id
        selected = next(
            (
                media
                for media in db_rom.owned_media
                if media.id == selected_id
                and media.role is RomOwnedMediaRole.LOGO
                and media.state is RomOwnedMediaState.ACTIVE
                and media.owned_path
            ),
            None,
        )
        hero_id = db_rom.active_owned_hero_media_id
        hero = next(
            (
                media
                for media in db_rom.owned_media
                if media.id == hero_id
                and media.role is RomOwnedMediaRole.HERO
                and media.state is RomOwnedMediaState.ACTIVE
                and media.owned_path
            ),
            None,
        )
        return response.model_copy(
            update={
                "active_owned_logo_content_url": (
                    f"/api/roms/{db_rom.id}/media/{selected.id}/content"
                    if selected is not None
                    else None
                ),
                "active_owned_hero_content_url": (
                    f"/api/roms/{db_rom.id}/media/{hero.id}/content"
                    if hero is not None
                    else None
                ),
            }
        )

    @field_validator("user_saves")
    def sort_user_saves(cls, v: list[SaveSchema]) -> list[SaveSchema]:
        return sorted(v, key=lambda x: x.updated_at, reverse=True)

    @field_validator("user_states")
    def sort_user_states(cls, v: list[StateSchema]) -> list[StateSchema]:
        return sorted(v, key=lambda x: x.updated_at, reverse=True)

    @field_validator("user_screenshots")
    def sort_user_screenshots(cls, v: list[ScreenshotSchema]) -> list[ScreenshotSchema]:
        return sorted(v, key=lambda x: x.created_at, reverse=True)


class OwnedLogoSelectionRequest(BaseModel):
    """Versioned selection of an owner-scoped logo candidate, or no logo."""

    media_id: int | None = Field(default=None, gt=0)
    expected_version: datetime


class OwnedHeroSelectionRequest(BaseModel):
    """Versioned selection of a persisted Hero candidate, or no Hero."""

    media_id: int | None = Field(default=None, gt=0)
    expected_version: datetime


class ProviderMediaRefreshResponse(BaseModel):
    """Canonical ROM plus URL-free publication outcomes from media refresh."""

    rom: DetailedRomSchema
    provider_media_outcomes: list[ProviderMediaRefreshOutcome] = Field(
        default_factory=list
    )


class RomFiltersDict(TypedDict):
    genres: list[str]
    franchises: list[str]
    collections: list[str]
    companies: list[str]
    game_modes: list[str]
    age_ratings: list[str]
    player_counts: list[str]
    regions: list[str]
    languages: list[str]
    tags: list[str]
    genre_ids: list[str]
    theme_ids: list[str]
    platforms: list[int]
