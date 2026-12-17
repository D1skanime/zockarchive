"""Response serialization for immutable download-manifest API resources."""

from urllib.parse import quote

from endpoints.responses.download_manifest import (
    DownloadManifestComponentSchema,
    DownloadManifestMemberSchema,
)
from endpoints.responses.download_manifest_delivery import (
    DownloadManifestAttachmentSchema,
    DownloadManifestPlanEntrySchema,
    DownloadManifestPlanSchema,
    DownloadManifestResponse,
)
from handler.download_manifest_delivery import manifest_standard_delivery_source_kind
from models.download_manifest import DownloadManifest


def serialize_download_manifest(manifest: DownloadManifest) -> DownloadManifestResponse:
    """Expose manifest-owned files and transfer entries without source paths."""
    components = sorted(manifest.components, key=lambda item: item.component_id)
    members = sorted(
        (member for component in components for member in component.members),
        key=lambda member: member.id,
    )
    return DownloadManifestResponse(
        id=manifest.id,
        created_at=manifest.created_at,
        expires_at=manifest.expires_at,
        components=[
            DownloadManifestComponentSchema(
                component_id=component.component_id,
                kind=component.component.kind.value,
            )
            for component in components
        ],
        members=[
            DownloadManifestMemberSchema(
                file_id=member.public_id,
                destination=member.destination,
                size=member.size_bytes,
                sha256=member.sha256,
                snapshot=member.snapshot,
                source_version_id=member.source_version_id,
                evidence_status=("ready" if member.source_version_id else "legacy"),
                prepared_bytes=member.size_bytes,
                download=f"/api/download-manifests/{manifest.id}/files/{member.public_id}",
            )
            for member in members
        ],
        transfer_plan=(
            DownloadManifestPlanSchema(
                id=manifest.order.id,
                revision=manifest.order.revision,
                entries=[
                    DownloadManifestPlanEntrySchema(
                        entry_id=entry.public_id,
                        member_id=entry.member.public_id,
                        ordinal=entry.ordinal,
                        kind=entry.kind.value,
                        destination=entry.destination,
                        source_version_id=entry.source_version_id,
                        byte_offset=entry.byte_offset,
                        byte_length=entry.byte_length,
                        evidence_sha256=entry.evidence_sha256,
                        evidence_block_start=entry.evidence_block_start,
                        evidence_block_end=entry.evidence_block_end,
                        download=_plan_entry_download(manifest.id, entry),
                    )
                    for entry in manifest.order.entries
                ],
            )
            if manifest.order is not None
            else None
        ),
        standard_delivery=DownloadManifestAttachmentSchema(
            download=f"/api/download-manifests/{manifest.id}/attachment",
            source_kind=manifest_standard_delivery_source_kind(manifest),
        ),
    )


def _plan_entry_download(manifest_id: str, entry) -> str | None:
    """Expose stable session-authenticated URLs for complete originals only.

    Raw transfer-part links remain available solely for already persisted
    enhanced-mode compatibility entries.  Standard originals use the member
    route so a browser can retry or resume without a script-supplied header.
    """
    if entry.kind.value in {"archive_member", "original_companion"}:
        return f"/api/download-manifests/{manifest_id}/files/{entry.member.public_id}"
    if entry.kind.value == "transfer_part":
        return (
            f"/api/download-manifests/{manifest_id}/plan-entries/"
            f"{entry.public_id}/content?if_match="
            f"{quote(entry.member.snapshot, safe='')}"
        )
    return None
