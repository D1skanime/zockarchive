from pydantic import ConfigDict, Field, field_validator, model_validator

from .base import BaseModel, UTCDatetime


class DownloadManifestCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    component_ids: list[int] | None = Field(default=None, min_length=1, max_length=100)
    archive_set_id: int | None = Field(default=None, ge=1)
    selected_member_ids: list[int] | None = Field(
        default=None, min_length=1, max_length=4096
    )
    whole_folder: bool | None = None
    prepare_only: bool = False

    @field_validator("component_ids")
    @classmethod
    def validate_component_ids(cls, value: list[int] | None) -> list[int] | None:
        if value is not None and (
            any(component_id <= 0 for component_id in value)
            or len(value) != len(set(value))
        ):
            raise ValueError("component ids must be unique positive integers")
        return value

    @field_validator("selected_member_ids")
    @classmethod
    def validate_selected_member_ids(cls, value: list[int] | None) -> list[int] | None:
        if value is not None and len(value) != len(set(value)):
            raise ValueError("selected member ids must be unique")
        return value

    @model_validator(mode="after")
    def validate_whole_folder_selection(self) -> "DownloadManifestCreateRequest":
        """Keep folder selection bound to its verified server-side inventory."""
        if self.whole_folder is not True:
            if self.prepare_only:
                raise ValueError("folder preparation requires whole folder mode")
            if self.whole_folder is False:
                raise ValueError("whole folder selection must be enabled")
            return self
        if any(
            selection is not None
            for selection in (
                self.component_ids,
                self.archive_set_id,
            )
        ):
            raise ValueError("whole folder selection cannot include other selections")
        if self.prepare_only and self.selected_member_ids is not None:
            raise ValueError("folder preparation cannot include member selection")
        return self


class DownloadManifestComponentSchema(BaseModel):
    component_id: int
    kind: str


class DownloadManifestMemberSchema(BaseModel):
    file_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    destination: str
    size: int = Field(ge=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    snapshot: str = Field(pattern=r'^".+"$')
    download: str = Field(
        pattern=r"^/api/download-manifests/[0-9a-f-]{36}/files/[0-9a-f-]{36}$"
    )


class DownloadManifestAttachmentSchema(BaseModel):
    """One server-built attachment preserving manifest member destinations."""

    download: str = Field(pattern=r"^/api/download-manifests/[0-9a-f-]{36}/attachment$")


class DownloadManifestResponse(BaseModel):
    schema_version: int = 1
    id: str
    created_at: UTCDatetime
    expires_at: UTCDatetime
    components: list[DownloadManifestComponentSchema]
    members: list[DownloadManifestMemberSchema]
    standard_delivery: DownloadManifestAttachmentSchema | None = None
