from pydantic import ConfigDict, Field, field_validator

from .base import BaseModel


class CatalogRemovalRequestItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rom_id: int = Field(ge=1)
    exclude_from_future_scans: bool = False


class CatalogRemovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[CatalogRemovalRequestItem] = Field(min_length=1, max_length=100)

    @field_validator("items")
    @classmethod
    def validate_items(
        cls, value: list[CatalogRemovalRequestItem]
    ) -> list[CatalogRemovalRequestItem]:
        if len(value) != len({item.rom_id for item in value}):
            raise ValueError("rom ids must be unique")
        return value


class CatalogRemovalItemSchema(BaseModel):
    rom_id: int
    retained_catalog_id: int
    retained_saves: int
    retained_states: int
    retained_play_sessions: int
    cleanup_pending: int
    exact_exclusion_committed: bool


class CatalogRemovalErrorSchema(BaseModel):
    rom_id: int
    code: str
    message: str


class CatalogRemovalResponse(BaseModel):
    successful_items: int
    failed_ids: list[int]
    errors: list[CatalogRemovalErrorSchema]
    items: list[CatalogRemovalItemSchema]
    source_files_preserved: bool = True
    retained_user_data: bool = True
