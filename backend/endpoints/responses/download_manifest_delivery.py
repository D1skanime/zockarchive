from typing import Literal

from pydantic import Field

from .base import BaseModel, UTCDatetime
from .download_manifest import (
    DownloadManifestComponentSchema,
    DownloadManifestMemberSchema,
)


class DownloadManifestAttachmentSchema(BaseModel):
    """One server-built attachment preserving manifest member destinations."""

    download: str = Field(pattern=r"^/api/download-manifests/[0-9a-f-]{36}/attachment$")
    source_kind: Literal["file", "folder"]


class DownloadManifestResponse(BaseModel):
    schema_version: int = 1
    id: str
    created_at: UTCDatetime
    expires_at: UTCDatetime
    components: list[DownloadManifestComponentSchema]
    members: list[DownloadManifestMemberSchema]
    standard_delivery: DownloadManifestAttachmentSchema | None = None
