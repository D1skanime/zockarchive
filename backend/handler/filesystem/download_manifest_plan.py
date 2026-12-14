"""Construct immutable, path-free original-file transfer plans.

The plan is derived only from a personal manifest's authorized members and
ready source-version evidence. It never opens a library source, creates an
archive, or stores source paths.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from config import (
    DOWNLOAD_MANIFEST_RAW_PART_SIZE_BYTES,
    DOWNLOAD_MANIFEST_RAW_PART_THRESHOLD_BYTES,
)
from models.download_manifest import (
    DownloadManifest,
    DownloadManifestMember,
    DownloadManifestOrder,
    DownloadManifestPlanEntry,
    DownloadManifestPlanEntryKind,
)
from models.download_source_version import DownloadSourceVersionStatus

DOWNLOAD_MANIFEST_PLAN_REVISION = "original-part-v1"


def build_download_manifest_plan(
    manifest: DownloadManifest,
    ordered_member_ids: Sequence[int],
    archive_member_ids: Iterable[int] = (),
) -> DownloadManifestOrder:
    """Create or return the single immutable transfer plan for a manifest.

    Archive policy order is supplied by the manifest creator because component
    grouping is not an archive-set ordering guarantee. Every entry references
    source-version evidence, never a storage path or copied source byte.
    """
    if manifest.order is not None:
        return manifest.order

    members = {
        member.manifest_member_id: member
        for component in manifest.components
        for member in component.members
    }
    if len(members) != len(ordered_member_ids) or set(ordered_member_ids) != set(
        members
    ):
        raise ValueError("manifest plan member order is unavailable")

    archive_ids = set(archive_member_ids)
    if not archive_ids.issubset(members):
        raise ValueError("manifest plan archive members are unavailable")

    order = DownloadManifestOrder(revision=DOWNLOAD_MANIFEST_PLAN_REVISION)
    ordinal = 0
    for source_member_id in ordered_member_ids:
        member = members[source_member_id]
        version = member.source_version
        if (
            version is None
            or version.status is not DownloadSourceVersionStatus.READY
            or version.content_sha256 is None
            or member.source_version_id != version.id
        ):
            raise ValueError("manifest plan source evidence is unavailable")
        block_digests = tuple(version.block_digests)
        _validate_block_index(
            version.size_bytes, version.block_size_bytes, block_digests
        )
        is_archive_member = source_member_id in archive_ids
        if (
            not is_archive_member
            and version.size_bytes >= DOWNLOAD_MANIFEST_RAW_PART_THRESHOLD_BYTES
            and version.size_bytes > 0
        ):
            entries, ordinal = _raw_part_entries(member, ordinal)
            order.entries.extend(entries)
        else:
            order.entries.append(
                _entry(
                    member,
                    ordinal,
                    (
                        DownloadManifestPlanEntryKind.ARCHIVE_MEMBER
                        if is_archive_member
                        else DownloadManifestPlanEntryKind.ORIGINAL_COMPANION
                    ),
                    byte_offset=0,
                    byte_length=version.size_bytes,
                    evidence_sha256=version.content_sha256,
                    evidence_block_start=0 if block_digests else None,
                    evidence_block_end=(
                        len(block_digests) - 1 if block_digests else None
                    ),
                )
            )
            ordinal += 1
        for block in block_digests:
            order.entries.append(
                _entry(
                    member,
                    ordinal,
                    DownloadManifestPlanEntryKind.DIGEST_BLOCK,
                    byte_offset=block.ordinal * version.block_size_bytes,
                    byte_length=block.byte_length,
                    evidence_sha256=block.sha256,
                    evidence_block_start=block.ordinal,
                    evidence_block_end=block.ordinal,
                    source_block_digest_id=block.id,
                )
            )
            ordinal += 1
    return order


def _raw_part_entries(
    member: DownloadManifestMember, ordinal: int
) -> tuple[list[DownloadManifestPlanEntry], int]:
    """Split a large individual original into deterministic bounded raw ranges."""
    version = member.source_version
    if version is None or version.block_size_bytes is None:
        raise ValueError("manifest plan source evidence is unavailable")
    # Each enhanced transfer part must be a union of complete prepared digest
    # blocks. This lets the browser prove a persisted part without another
    # source read or an unbounded local buffer.
    part_size = max(
        version.block_size_bytes,
        (DOWNLOAD_MANIFEST_RAW_PART_SIZE_BYTES // version.block_size_bytes)
        * version.block_size_bytes,
    )
    entries: list[DownloadManifestPlanEntry] = []
    offset = 0
    while offset < version.size_bytes:
        length = min(part_size, version.size_bytes - offset)
        evidence_block_start = offset // version.block_size_bytes
        evidence_block_end = (offset + length - 1) // version.block_size_bytes
        entries.append(
            _entry(
                member,
                ordinal,
                DownloadManifestPlanEntryKind.TRANSFER_PART,
                byte_offset=offset,
                byte_length=length,
                evidence_block_start=evidence_block_start,
                evidence_block_end=evidence_block_end,
            )
        )
        offset += length
        ordinal += 1
    return entries, ordinal


def _entry(
    member: DownloadManifestMember,
    ordinal: int,
    kind: DownloadManifestPlanEntryKind,
    *,
    byte_offset: int,
    byte_length: int,
    evidence_sha256: str | None = None,
    evidence_block_start: int | None = None,
    evidence_block_end: int | None = None,
    source_block_digest_id: int | None = None,
) -> DownloadManifestPlanEntry:
    if member.source_version_id is None:
        raise ValueError("manifest plan source evidence is unavailable")
    return DownloadManifestPlanEntry(
        member=member,
        source_version_id=member.source_version_id,
        source_block_digest_id=source_block_digest_id,
        ordinal=ordinal,
        kind=kind,
        destination=member.destination,
        byte_offset=byte_offset,
        byte_length=byte_length,
        evidence_sha256=evidence_sha256,
        evidence_block_start=evidence_block_start,
        evidence_block_end=evidence_block_end,
    )


def _validate_block_index(
    size_bytes: int, block_size_bytes: int | None, blocks: tuple
) -> None:
    """Reject incomplete or non-contiguous evidence before publishing a plan."""
    if block_size_bytes is None or block_size_bytes <= 0:
        raise ValueError("manifest plan source evidence is unavailable")
    expected_count = (size_bytes + block_size_bytes - 1) // block_size_bytes
    if len(blocks) != expected_count:
        raise ValueError("manifest plan source evidence is unavailable")
    for ordinal, block in enumerate(blocks):
        expected_length = min(block_size_bytes, size_bytes - ordinal * block_size_bytes)
        if block.ordinal != ordinal or block.byte_length != expected_length:
            raise ValueError("manifest plan source evidence is unavailable")
