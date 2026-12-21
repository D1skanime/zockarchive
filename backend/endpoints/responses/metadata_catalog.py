"""HTTP contracts for the installation-local metadata catalog operator flow."""

from pydantic import BaseModel, ConfigDict, Field


class CatalogGenerationResponse(BaseModel):
    id: int
    state: str
    entry_count: int
    manifest_digest: str


class CatalogDraftCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: str = Field(min_length=1, max_length=120)
    rom_id: int | None = None
    component_id: int | None = None
    source_label: str = Field(min_length=1, max_length=400)


class CatalogDraftFieldWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str = Field(min_length=1, max_length=64)
    locale: str = Field(default="", max_length=35)
    value: str = Field(min_length=1, max_length=20_000)
    provenance: dict[str, str] = Field(default_factory=dict)
    rights_confirmed: bool = False


class CatalogDraftResponse(BaseModel):
    id: int
    namespace: str
    catalog_id: str
    status: str
    source_label: str
    exportable_fields: int
