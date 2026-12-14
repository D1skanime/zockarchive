"""Capture and structural checks for deterministic manifest members."""

import binascii
import hashlib
import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from handler.download_manifest_evidence_contract import (
    DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM,
    DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION,
    DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
    DownloadManifestBlockEvidence,
    DownloadManifestMemberEvidence,
)
from models.download_manifest import DownloadManifestMember
from models.rom import Rom, RomComponentManifestMember

from .download_manifest_paths import download_manifest_destination

__all__ = [
    "DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM",
    "DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION",
    "DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES",
    "DownloadManifestBlockEvidence",
    "DownloadManifestMemberEvidence",
]


@dataclass(frozen=True)
class DescriptorIdentity:
    size_bytes: int
    mtime_ns: int
    device: int | None
    inode: int | None


def source_version_binding(member: RomComponentManifestMember) -> str:
    """Return an opaque scanner-bound version key without persisting a path."""
    canonical = b"\0".join(
        (
            str(member.id).encode(),
            str(member.size_bytes).encode(),
            member.sha256.encode(),
        )
    )
    return hashlib.sha256(canonical).hexdigest()


def capture_download_source_version(
    rom: Rom,
    member: RomComponentManifestMember,
    *,
    source_path_for_member: Callable[[Rom, RomComponentManifestMember], str],
    open_rom_hash: Callable[[str], Any],
    immutable_generation_for_member: Callable[
        [Rom, RomComponentManifestMember], str | None
    ],
) -> DownloadManifestMemberEvidence:
    """Capture reusable integrity evidence in one pass outside a DB transaction."""
    return capture_download_manifest_member(
        rom,
        member,
        "source-version",
        source_path_for_member=source_path_for_member,
        open_rom_hash=open_rom_hash,
        immutable_generation_for_member=immutable_generation_for_member,
    )


def download_manifest_snapshot(
    public_id: str, destination: str, size_bytes: int, sha256: str
) -> str:
    """Build the versioned strong validator from immutable captured evidence."""
    canonical = b"\0".join(
        (
            b"romm-manifest-v1",
            public_id.encode(),
            destination.encode(),
            str(size_bytes).encode(),
            sha256.encode(),
        )
    )
    return f'"{hashlib.sha256(canonical).hexdigest()}"'


def capture_download_manifest_member(
    rom: Rom,
    member: RomComponentManifestMember,
    public_id: str,
    *,
    source_path_for_member: Callable[[Rom, RomComponentManifestMember], str],
    open_rom_hash: Callable[[str], Any],
    immutable_generation_for_member: Callable[
        [Rom, RomComponentManifestMember], str | None
    ],
) -> DownloadManifestMemberEvidence:
    """Capture whole-file and bounded block digests in one source pass."""
    destination = download_manifest_destination(rom, member)
    try:
        with open_rom_hash(source_path_for_member(rom, member)) as source:
            before = os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("PC component manifest source is unavailable")
            sha256_digest, crc32, block_buffer = hashlib.sha256(), 0, bytearray()
            block_digests: list[DownloadManifestBlockEvidence] = []
            while chunk := os.read(source.fileno(), 1024 * 1024):
                sha256_digest.update(chunk)
                crc32 = binascii.crc32(chunk, crc32)
                block_buffer.extend(chunk)
                _append_complete_blocks(block_buffer, block_digests)
            _append_final_block(block_buffer, block_digests)
            sha256, after = sha256_digest.hexdigest(), os.fstat(source.fileno())
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("PC component manifest source is unavailable") from exc
    if (
        _stat_indicators(before) != _stat_indicators(after)
        or before.st_size != member.size_bytes
        or sha256 != member.sha256.lower()
    ):
        raise ValueError("PC component manifest source changed")
    return DownloadManifestMemberEvidence(
        destination,
        before.st_size,
        sha256,
        download_manifest_snapshot(public_id, destination, before.st_size, sha256),
        before.st_mtime_ns,
        before.st_dev if hasattr(before, "st_dev") else None,
        before.st_ino if hasattr(before, "st_ino") else None,
        crc32,
        tuple(block_digests),
        immutable_generation_for_member(rom, member),
    )


def open_verified_download_manifest_member_source(
    rom: Rom,
    persisted_member: DownloadManifestMember,
    *,
    source_path_for_member: Callable[[Rom, RomComponentManifestMember], str],
    open_rom_read: Callable[[str], Any],
) -> tuple[Any, int, str]:
    """Open a descriptor after checking its captured structural identity."""
    source = None
    try:
        member = persisted_member.manifest_member
        destination = download_manifest_destination(rom, member)
        source = open_rom_read(source_path_for_member(rom, member))
        before, after = os.fstat(source.fileno()), os.fstat(source.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("PC component manifest source is unavailable")
        snapshot = download_manifest_snapshot(
            persisted_member.public_id,
            destination,
            persisted_member.size_bytes,
            persisted_member.sha256.lower(),
        )
        if (
            _stat_indicators(before) != _stat_indicators(after)
            or destination != persisted_member.destination
            or before.st_size != persisted_member.size_bytes
            or snapshot != persisted_member.snapshot
            or _descriptor_identity(before)
            != persisted_descriptor_identity(persisted_member)
        ):
            raise ValueError("PC component manifest source changed")
        return source, before.st_size, persisted_member.snapshot
    except Exception:
        if source is not None:
            source.close()
        raise


def light_revalidate_download_manifest_member(
    rom: Rom,
    member: RomComponentManifestMember,
    evidence: DownloadManifestMemberEvidence | Any,
    *,
    source_path_for_member: Callable[[Rom, RomComponentManifestMember], str],
    open_rom_stat: Callable[[str], Any],
) -> str:
    """Compare current cheap indicators only, without rehashing content."""
    try:
        with open_rom_stat(source_path_for_member(rom, member)) as source:
            current = source.stat()
    except Exception:
        return "SOURCE_CHANGED"
    return (
        "UNCHANGED_BY_LIGHT_CHECK"
        if _descriptor_identity(current)
        == DescriptorIdentity(
            evidence.size_bytes, evidence.mtime_ns, evidence.device, evidence.inode
        )
        else "SOURCE_CHANGED"
    )


def descriptor_identity(source: Any) -> DescriptorIdentity:
    return _descriptor_identity(os.fstat(source.fileno()))


def persisted_descriptor_identity(
    persisted_member: DownloadManifestMember,
) -> DescriptorIdentity:
    if persisted_member.device is None or persisted_member.inode is None:
        raise ValueError("manifest archive source is incomplete")
    return DescriptorIdentity(
        persisted_member.size_bytes,
        persisted_member.mtime_ns,
        persisted_member.device,
        persisted_member.inode,
    )


def _append_complete_blocks(
    buffer: bytearray, output: list[DownloadManifestBlockEvidence]
) -> None:
    while len(buffer) >= DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES:
        _append_block(bytes(buffer[:DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES]), output)
        del buffer[:DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES]


def _append_final_block(
    buffer: bytearray, output: list[DownloadManifestBlockEvidence]
) -> None:
    if buffer:
        _append_block(bytes(buffer), output)


def _append_block(block: bytes, output: list[DownloadManifestBlockEvidence]) -> None:
    output.append(
        DownloadManifestBlockEvidence(
            len(output), len(block), hashlib.sha256(block).hexdigest()
        )
    )


def _stat_indicators(current: Any) -> tuple[int, int, int, int]:
    return current.st_size, current.st_mtime_ns, current.st_dev, current.st_ino


def _descriptor_identity(current: Any) -> DescriptorIdentity:
    return DescriptorIdentity(
        current.st_size,
        current.st_mtime_ns,
        current.st_dev if hasattr(current, "st_dev") else None,
        current.st_ino if hasattr(current, "st_ino") else None,
    )
