"""Persist the deterministic ZIP representation of captured manifest evidence.

The archive rows bind a ready manifest to one verified logical version. They do
not retain source bytes, so later delivery must still verify every block before
it is emitted.
"""

from __future__ import annotations

import hashlib

from sqlalchemy.orm import Session

from handler.filesystem.download_manifest_transfer import (
    DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM,
    DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION,
    DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
    DownloadManifestMemberEvidence,
)
from models.download_manifest import (
    DownloadManifest,
    DownloadManifestArchiveEntry,
    DownloadManifestBlockDigest,
    DownloadManifestMember,
)
from utils.deterministic_zip64 import (
    ARCHIVE_FORMAT_REVISION,
    DeterministicZipEntry,
    DeterministicZipLayout,
    archive_etag,
)

CapturedManifestMembers = list[
    tuple[DownloadManifestMember, DownloadManifestMemberEvidence]
]


def persist_archive_representation(
    session: Session,
    manifest: DownloadManifest,
    captured_members: CapturedManifestMembers,
) -> bool:
    """Store the ZIP64 layout and fixed-size block index when capture is complete."""
    if not all(
        _has_complete_block_evidence(pending_member.size_bytes, evidence)
        for pending_member, evidence in captured_members
    ):
        return False

    manifest.block_hash_algorithm = DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM
    manifest.block_hash_revision = DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION
    manifest.block_size_bytes = DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
    generation_binding = _block_index_binding(captured_members)
    layout = DeterministicZipLayout.from_entries(
        ARCHIVE_FORMAT_REVISION,
        [
            DeterministicZipEntry(
                ordinal=ordinal,
                destination=pending_member.destination,
                size_bytes=pending_member.size_bytes,
                crc32=evidence.crc32,
            )
            for ordinal, (pending_member, evidence) in enumerate(captured_members)
        ],
    )
    manifest.archive_format_revision = layout.revision
    manifest.archive_member_count = len(layout.entries)
    manifest.archive_total_size_bytes = layout.content_length
    manifest.archive_generation_binding = generation_binding
    manifest.archive_etag = archive_etag(layout, generation_binding)

    for (pending_member, evidence), entry_layout in zip(
        captured_members, layout.entries, strict=True
    ):
        if (
            pending_member.id is None
            or pending_member.download_manifest_component_id is None
        ):
            raise ValueError("manifest archive evidence is unavailable")
        session.add(
            DownloadManifestArchiveEntry(
                manifest_id=manifest.id,
                download_manifest_component_id=(
                    pending_member.download_manifest_component_id
                ),
                download_manifest_member_id=pending_member.id,
                ordinal=entry_layout.entry.ordinal,
                crc32=evidence.crc32,
                local_header_offset=entry_layout.local_header_offset,
                data_offset=entry_layout.data_offset,
                data_length=entry_layout.data_length,
                central_directory_offset=entry_layout.central_directory_offset,
                central_directory_length=len(entry_layout.central_record),
            )
        )
        for block in evidence.block_digests:
            session.add(
                DownloadManifestBlockDigest(
                    download_manifest_member_id=pending_member.id,
                    ordinal=block.ordinal,
                    byte_length=block.byte_length,
                    sha256=block.sha256,
                )
            )
    return True


def _has_complete_block_evidence(
    size_bytes: int, evidence: DownloadManifestMemberEvidence
) -> bool:
    """Accept only the contiguous fixed-size index emitted by the capture scan."""
    block_digests = evidence.block_digests
    expected_count = (size_bytes + DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES - 1) // (
        DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
    )
    if len(block_digests) != expected_count:
        return False
    for ordinal, block in enumerate(block_digests):
        expected_length = min(
            DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
            size_bytes - ordinal * DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
        )
        if (
            block.ordinal != ordinal
            or block.byte_length != expected_length
            or len(block.sha256) != 64
            or any(character not in "0123456789abcdef" for character in block.sha256)
        ):
            return False
    return True


def _block_index_binding(captured_members: CapturedManifestMembers) -> str:
    """Commit the archive ETag to the ordered persisted logical-version index."""
    digest = hashlib.sha256()
    digest.update(DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM.encode())
    digest.update(b"\0")
    digest.update(DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION.encode())
    digest.update(b"\0")
    digest.update(DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES.to_bytes(8, "big"))
    for pending_member, evidence in captured_members:
        digest.update(b"\0")
        digest.update(pending_member.destination.encode("utf-8"))
        for block in evidence.block_digests:
            digest.update(block.ordinal.to_bytes(8, "big"))
            digest.update(block.byte_length.to_bytes(8, "big"))
            digest.update(bytes.fromhex(block.sha256))
    return digest.hexdigest()
