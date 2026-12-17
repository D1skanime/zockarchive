from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Protocol

from handler.download_manifest_evidence_contract import (
    DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM,
    DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION,
    DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
)
from models.download_manifest import (
    DownloadManifest,
    DownloadManifestMember,
    DownloadManifestStatus,
)
from utils.deterministic_zip64 import ARCHIVE_FORMAT_REVISION

if TYPE_CHECKING:
    from handler.filesystem.download_manifest_transfer import (
        DownloadManifestTransferResult,
    )
    from handler.filesystem.roms_handler import (
        DownloadManifestMemberEvidence,
    )
    from handler.storage.read_context import MappingReadContext
    from models.rom import Rom, RomComponentManifestMember
    from utils.zip_cache import AuthorizedZipSource


class ManifestFilesystem(Protocol):
    def capture_download_manifest_member(
        self, rom: Rom, member: RomComponentManifestMember, public_id: str
    ) -> DownloadManifestMemberEvidence: ...

    def capture_download_source_version(
        self, rom: Rom, member: RomComponentManifestMember
    ) -> DownloadManifestMemberEvidence: ...

    def light_revalidate_download_manifest_member(
        self, rom: Rom, member: RomComponentManifestMember, evidence: object
    ) -> str: ...

    async def open_verified_download_manifest_member(
        self,
        rom: Rom,
        persisted_member: DownloadManifestMember,
        invalidate_representation: Callable[[], None],
    ) -> DownloadManifestTransferResult: ...

    async def open_verified_archive_manifest_member(
        self,
        rom: Rom,
        persisted_member: DownloadManifestMember,
        invalidate_representation: Callable[[], None],
    ) -> object: ...


def preflight_manifest_members(
    manifest: DownloadManifest,
) -> list[AuthorizedZipSource]:
    """Open current mapping-bound ZIP sources from immutable manifest evidence."""
    from handler.storage.read_context import MappingReadContext

    mapping = None
    sources: list[AuthorizedZipSource] = []
    try:
        mapping = _mapping_for_manifest(manifest)
        context = MappingReadContext(mapping.id, mapping.version)
        context.validate()
        for component in manifest.components:
            for persisted_member in component.members:
                sources.append(
                    _preflight_manifest_member(
                        manifest, persisted_member, context, mapping.relative_path
                    )
                )
    except Exception:
        for source in sources:
            source.access.close()
        raise
    return sources


def preflight_archive_manifest_members(manifest: DownloadManifest) -> None:
    """Validate archive admission without retaining one descriptor per member.

    This confirms mapping authorization and structural identity only. Delivery
    must still read and hash each requested block before it emits source bytes.
    """
    from handler.storage.read_context import MappingReadContext

    _validate_archive_contract(manifest)
    mapping = _mapping_for_manifest(manifest)
    context = MappingReadContext(mapping.id, mapping.version)
    context.validate()
    for component in manifest.components:
        for persisted_member in component.members:
            source = _preflight_manifest_member(
                manifest, persisted_member, context, mapping.relative_path
            )
            try:
                # This admission check must not retain a descriptor or limiter
                # slot while checking a later member.
                pass
            finally:
                source.access.close()


def _validate_archive_contract(manifest: DownloadManifest) -> None:
    """Reject incomplete persisted ZIP evidence before source descriptors open."""
    representation = (
        manifest.archive_format_revision,
        manifest.archive_etag,
        manifest.archive_member_count,
        manifest.archive_total_size_bytes,
        manifest.block_hash_algorithm,
        manifest.block_hash_revision,
        manifest.block_size_bytes,
    )
    if all(value is None for value in representation):
        return
    if (
        manifest.status is not DownloadManifestStatus.VALID
        or manifest.archive_format_revision != ARCHIVE_FORMAT_REVISION
        or not manifest.archive_etag
        or manifest.archive_member_count is None
        or manifest.archive_total_size_bytes is None
        or manifest.block_hash_algorithm != DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM
        or manifest.block_hash_revision != DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION
        or manifest.block_size_bytes != DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
    ):
        raise ValueError("manifest archive representation is unavailable")
    entries = manifest.archive_entries
    members = [
        member for component in manifest.components for member in component.members
    ]
    if (
        len(entries) != manifest.archive_member_count
        or len(entries) != len(members)
        or [entry.ordinal for entry in entries] != list(range(len(entries)))
        or {entry.download_manifest_member_id for entry in entries}
        != {member.id for member in members}
    ):
        raise ValueError("manifest archive representation is unavailable")
    if any(
        entry.data_length < 0
        or entry.local_header_offset < 0
        or entry.data_offset < entry.local_header_offset
        or entry.central_directory_offset < entry.data_offset + entry.data_length
        or entry.central_directory_length < 0
        for entry in entries
    ):
        raise ValueError("manifest archive representation is unavailable")
    if any(
        not _has_complete_block_index(member, manifest.block_size_bytes)
        for member in members
    ):
        raise ValueError("manifest archive representation is unavailable")


def _has_complete_block_index(
    member: DownloadManifestMember, block_size_bytes: int | None
) -> bool:
    if block_size_bytes is None or block_size_bytes <= 0:
        return False
    expected_count = (member.size_bytes + block_size_bytes - 1) // block_size_bytes
    source_version = member.source_version
    if source_version is None or len(source_version.block_digests) != expected_count:
        return False
    for ordinal, block in enumerate(source_version.block_digests):
        expected_length = min(
            block_size_bytes, member.size_bytes - ordinal * block_size_bytes
        )
        if (
            block.ordinal != ordinal
            or block.byte_length != expected_length
            or len(block.sha256) != 64
            or any(character not in "0123456789abcdef" for character in block.sha256)
        ):
            return False
    return True


def _mapping_for_manifest(manifest: DownloadManifest):
    from handler.database import db_storage_handler

    return db_storage_handler.path_mapping(
        manifest.rom.platform_id, manifest.rom.full_path
    )


def _preflight_manifest_member(
    manifest: DownloadManifest,
    persisted_member: DownloadManifestMember,
    context: MappingReadContext,
    mapping_relative_path: str,
) -> AuthorizedZipSource:
    """Bind one persisted manifest member to an authorized current source."""
    # Import filesystem leaves only once the database handler package is fully
    # initialized. Importing this module at package initialization otherwise
    # makes metadata providers observe a partially initialized filesystem API.
    from handler.filesystem.download_manifest_paths import manifest_member_source_path
    from handler.filesystem.storage_policy import StorageOperation
    from handler.filesystem.storage_resolver import normalize_relative_path
    from utils.zip_cache import AuthorizedZipSource, ZipFileEntry

    member = persisted_member.manifest_member
    source_path = manifest_member_source_path(manifest.rom, member)
    try:
        logical_path = PurePosixPath(source_path).relative_to(
            PurePosixPath(mapping_relative_path)
        )
        normalized_path = normalize_relative_path(logical_path.as_posix())
        destination = normalize_relative_path(persisted_member.destination)
    except ValueError as error:
        raise ValueError("manifest source is unavailable") from error

    access = context.open(
        StorageOperation.DOWNLOAD,
        normalized_path,
        first_use_operation="download",
    )
    try:
        current = os.fstat(access.fileno())
        context.boundary()
        if (
            current.st_size != persisted_member.size_bytes
            or current.st_mtime_ns != persisted_member.mtime_ns
            or persisted_member.device is None
            or current.st_dev != persisted_member.device
            or persisted_member.inode is None
            or current.st_ino != persisted_member.inode
        ):
            raise ValueError("manifest source changed")
        return AuthorizedZipSource(
            entry=ZipFileEntry(
                download_name=destination,
                mapping_id=context.mapping_id,
                expected_mapping_revision=context.expected_revision,
                logical_path=normalized_path,
                file_size_bytes=current.st_size,
                updated_at_epoch=current.st_mtime_ns / 1_000_000_000,
            ),
            context=context,
            access=access,
        )
    except Exception:
        access.close()
        raise
