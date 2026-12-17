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


class DownloadManifestPlanEntrySchema(BaseModel):
    """Path-free immutable original-file or verification entry metadata."""

    entry_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    member_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    ordinal: int = Field(ge=0)
    kind: Literal[
        "archive_member", "original_companion", "transfer_part", "digest_block"
    ]
    destination: str
    source_version_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    byte_offset: int = Field(ge=0)
    byte_length: int = Field(ge=0)
    evidence_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    evidence_block_start: int | None = Field(default=None, ge=0)
    evidence_block_end: int | None = Field(default=None, ge=0)
    download: str | None = Field(
        default=None,
        pattern=(
            r"^/api/download-manifests/[0-9a-f-]{36}/(?:files/[0-9a-f-]{36}"
            r"|plan-entries/[0-9a-f-]{36}/content\?if_match=[A-Za-z0-9%._~-]+)$"
        ),
    )


class DownloadManifestPlanSchema(BaseModel):
    """The shared order consumed by normal and enhanced browser download modes."""

    id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    revision: str
    entries: list[DownloadManifestPlanEntrySchema]


class DownloadManifestResponse(BaseModel):
    schema_version: int = 1
    id: str
    created_at: UTCDatetime
    expires_at: UTCDatetime
    components: list[DownloadManifestComponentSchema]
    members: list[DownloadManifestMemberSchema]
    transfer_plan: DownloadManifestPlanSchema | None = None
    standard_delivery: DownloadManifestAttachmentSchema | None = None
