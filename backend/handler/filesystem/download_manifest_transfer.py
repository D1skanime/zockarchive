"""Verified immutable-manifest transfer mechanics.

This leaf owns evidence, descriptor validation and lease cleanup. Its callers
provide storage-bound callbacks so mapping and read-only policy remain at the
filesystem handler facade.
"""

import asyncio
import binascii
import hashlib
import os
import stat
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from models.download_manifest import DownloadManifestMember
from models.rom import Rom, RomComponentManifestMember
from utils.rate_limiter import ConcurrencyLimiter

from .download_manifest_paths import download_manifest_destination

DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM = "sha256"
DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION = "za-block-sha256-v1"
# Four MiB bounds one delivery buffer while avoiding one NAS read per tiny range.
DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES = 4 * 1024 * 1024


@dataclass(frozen=True)
class DownloadManifestBlockEvidence:
    """One contiguous block observed during the authoritative capture pass."""

    ordinal: int
    byte_length: int
    sha256: str


@dataclass(frozen=True)
class DownloadManifestMemberEvidence:
    """Captured, path-free evidence for one immutable download member."""

    destination: str
    size_bytes: int
    sha256: str
    snapshot: str
    mtime_ns: int
    device: int | None
    inode: int | None
    crc32: int
    block_digests: tuple[DownloadManifestBlockEvidence, ...]
    immutable_generation: str | None = None


class DownloadManifestTransferState(StrEnum):
    READY = "ready"
    SOURCE_CHANGED = "source_changed"


class ArchiveManifestSourceChanged(ValueError):
    """Stop an archive interval when its immutable descriptor evidence changes."""


@dataclass(frozen=True)
class _DescriptorIdentity:
    size_bytes: int
    mtime_ns: int
    device: int | None
    inode: int | None


@dataclass
class DownloadManifestTransferLease:
    """Own a verified source descriptor and its transfer slot until streaming ends."""

    size_bytes: int
    snapshot: str
    _source: Any
    _limiter: ConcurrencyLimiter
    _closed: bool = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._source.close()
        finally:
            self._limiter.release()

    def iter_chunks(self, start: int, length: int) -> Iterator[bytes]:
        if type(start) is not int or type(length) is not int:
            raise ValueError("Download range bounds must be integers")
        if start < 0 or length < 0 or start > self.size_bytes:
            raise ValueError("Download range bounds are invalid")
        if length > self.size_bytes - start:
            raise ValueError("Download range exceeds verified source size")

        remaining = length
        os.lseek(self._source.fileno(), start, os.SEEK_SET)
        try:
            while remaining:
                chunk = os.read(self._source.fileno(), min(1024 * 1024, remaining))
                if not chunk:
                    raise ArchiveManifestSourceChanged(
                        "manifest source ended during interval read"
                    )
                remaining -= len(chunk)
                yield chunk
        finally:
            self.close()


@dataclass
class ArchiveManifestTransferLease:
    """Own one archive interval descriptor and verify it again before release."""

    size_bytes: int
    snapshot: str
    _source: Any
    _limiter: ConcurrencyLimiter
    _persisted_identity: _DescriptorIdentity
    _opened_identity: _DescriptorIdentity
    _invalidate_representation: Callable[[], None]
    _closed: bool = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._source.close()
        finally:
            self._limiter.release()

    def iter_chunks(self, start: int, length: int) -> Iterator[bytes]:
        """Yield an exact interval, never seeking or reading an earlier prefix."""
        _validate_range(start, length, self.size_bytes)
        completed = False
        try:
            os.lseek(self._source.fileno(), start, os.SEEK_SET)
            remaining = length
            while remaining:
                try:
                    chunk = os.read(self._source.fileno(), min(1024 * 1024, remaining))
                except OSError as exc:
                    raise ArchiveManifestSourceChanged(
                        "manifest archive source read failed"
                    ) from exc
                if not chunk:
                    raise ArchiveManifestSourceChanged(
                        "manifest archive source ended during interval read"
                    )
                remaining -= len(chunk)
                yield chunk
            completed = True
        except ArchiveManifestSourceChanged:
            self._invalidate_representation()
            raise
        finally:
            try:
                if completed:
                    try:
                        self._verify_post_stream_identity()
                    except ArchiveManifestSourceChanged:
                        self._invalidate_representation()
                        raise
            finally:
                self.close()

    def _verify_post_stream_identity(self) -> None:
        try:
            current = _descriptor_identity(self._source)
        except OSError as exc:
            raise ArchiveManifestSourceChanged(
                "manifest archive source became unavailable"
            ) from exc
        if current != self._opened_identity or current != self._persisted_identity:
            raise ArchiveManifestSourceChanged("manifest archive source changed")


@dataclass(frozen=True)
class DownloadManifestTransferResult:
    state: DownloadManifestTransferState
    lease: DownloadManifestTransferLease | None = None


@dataclass(frozen=True)
class ArchiveManifestTransferResult:
    """Archive-specific result that retains descriptor identity until completion."""

    state: DownloadManifestTransferState
    lease: ArchiveManifestTransferLease | None = None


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
    """Fully verify one persisted source member through a HASH capability."""
    destination = download_manifest_destination(rom, member)
    try:
        source_path = source_path_for_member(rom, member)
        with open_rom_hash(source_path) as source:
            before = os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("PC component manifest source is unavailable")
            sha256_digest = hashlib.sha256()
            crc32 = 0
            block_digests: list[DownloadManifestBlockEvidence] = []
            block_buffer = bytearray()
            while chunk := os.read(source.fileno(), 1024 * 1024):
                sha256_digest.update(chunk)
                crc32 = binascii.crc32(chunk, crc32)
                block_buffer.extend(chunk)
                while len(block_buffer) >= DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES:
                    block = bytes(block_buffer[:DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES])
                    del block_buffer[:DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES]
                    block_digests.append(
                        DownloadManifestBlockEvidence(
                            ordinal=len(block_digests),
                            byte_length=len(block),
                            sha256=hashlib.sha256(block).hexdigest(),
                        )
                    )
            if block_buffer:
                block = bytes(block_buffer)
                block_digests.append(
                    DownloadManifestBlockEvidence(
                        ordinal=len(block_digests),
                        byte_length=len(block),
                        sha256=hashlib.sha256(block).hexdigest(),
                    )
                )
            sha256 = sha256_digest.hexdigest()
            after = os.fstat(source.fileno())
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("PC component manifest source is unavailable") from exc

    indicators = (before.st_size, before.st_mtime_ns, before.st_dev, before.st_ino)
    if indicators != (after.st_size, after.st_mtime_ns, after.st_dev, after.st_ino):
        raise ValueError("PC component manifest source changed")
    if before.st_size != member.size_bytes or sha256 != member.sha256.lower():
        raise ValueError("PC component manifest source changed")
    return DownloadManifestMemberEvidence(
        destination=destination,
        size_bytes=before.st_size,
        sha256=sha256,
        snapshot=download_manifest_snapshot(
            public_id, destination, before.st_size, sha256
        ),
        mtime_ns=before.st_mtime_ns,
        device=before.st_dev if hasattr(before, "st_dev") else None,
        inode=before.st_ino if hasattr(before, "st_ino") else None,
        crc32=crc32,
        block_digests=tuple(block_digests),
        immutable_generation=immutable_generation_for_member(rom, member),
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
        source_path = source_path_for_member(rom, member)
        source = open_rom_read(source_path)
        before = os.fstat(source.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("PC component manifest source is unavailable")
        after = os.fstat(source.fileno())
        before_indicators = (
            before.st_size,
            before.st_mtime_ns,
            before.st_dev,
            before.st_ino,
        )
        after_indicators = (
            after.st_size,
            after.st_mtime_ns,
            after.st_dev,
            after.st_ino,
        )
        snapshot = download_manifest_snapshot(
            persisted_member.public_id,
            destination,
            persisted_member.size_bytes,
            persisted_member.sha256.lower(),
        )
        if (
            before_indicators != after_indicators
            or destination != persisted_member.destination
            or before.st_size != persisted_member.size_bytes
            or snapshot != persisted_member.snapshot
            or before.st_mtime_ns != persisted_member.mtime_ns
            or persisted_member.device is None
            or before.st_dev != persisted_member.device
            or persisted_member.inode is None
            or before.st_ino != persisted_member.inode
        ):
            raise ValueError("PC component manifest source changed")
        return source, before.st_size, persisted_member.snapshot
    except Exception:
        if source is not None:
            source.close()
        raise


async def open_verified_download_manifest_member(
    rom: Rom,
    persisted_member: DownloadManifestMember,
    *,
    open_source: Callable[[Rom, DownloadManifestMember], tuple[Any, int, str]],
    limiter: ConcurrencyLimiter,
) -> DownloadManifestTransferResult:
    """Open one structurally unchanged descriptor for direct streaming."""
    await limiter.acquire()
    source = None
    lease_transferred = False
    verification = asyncio.create_task(
        asyncio.to_thread(open_source, rom, persisted_member)
    )
    try:
        source, size_bytes, snapshot = await asyncio.shield(verification)
        lease = DownloadManifestTransferLease(
            size_bytes=size_bytes,
            snapshot=snapshot,
            _source=source,
            _limiter=limiter,
        )
        lease_transferred = True
        return DownloadManifestTransferResult(
            state=DownloadManifestTransferState.READY,
            lease=lease,
        )
    except asyncio.CancelledError:
        try:
            source, _, _ = await verification
        except Exception:
            source = None
        else:
            source.close()
            source = None
        raise
    except Exception:
        return DownloadManifestTransferResult(
            state=DownloadManifestTransferState.SOURCE_CHANGED
        )
    finally:
        if not lease_transferred:
            try:
                if source is not None:
                    source.close()
            finally:
                limiter.release()


async def open_verified_archive_manifest_member(
    rom: Rom,
    persisted_member: DownloadManifestMember,
    *,
    open_source: Callable[[Rom, DownloadManifestMember], tuple[Any, int, str]],
    limiter: ConcurrencyLimiter,
    invalidate_representation: Callable[[], None],
) -> ArchiveManifestTransferResult:
    """Open one approved member for an archive data intersection.

    The caller supplies the existing mapping-bound opener. This leaf adds no
    resolver and opens a descriptor only when the layout requests that member.
    """
    await limiter.acquire()
    source = None
    lease_transferred = False
    verification = asyncio.create_task(
        asyncio.to_thread(open_source, rom, persisted_member)
    )
    try:
        source, size_bytes, snapshot = await asyncio.shield(verification)
        identity = _descriptor_identity(source)
        expected = _persisted_descriptor_identity(persisted_member)
        if (
            size_bytes != persisted_member.size_bytes
            or snapshot != persisted_member.snapshot
            or identity != expected
        ):
            raise ArchiveManifestSourceChanged("manifest archive source changed")
        lease = ArchiveManifestTransferLease(
            size_bytes=size_bytes,
            snapshot=snapshot,
            _source=source,
            _limiter=limiter,
            _persisted_identity=expected,
            _opened_identity=identity,
            _invalidate_representation=invalidate_representation,
        )
        lease_transferred = True
        return ArchiveManifestTransferResult(
            state=DownloadManifestTransferState.READY,
            lease=lease,
        )
    except asyncio.CancelledError:
        try:
            source, _, _ = await verification
        except Exception:
            source = None
        else:
            source.close()
            source = None
        raise
    except Exception:
        invalidate_representation()
        return ArchiveManifestTransferResult(
            state=DownloadManifestTransferState.SOURCE_CHANGED
        )
    finally:
        if not lease_transferred:
            try:
                if source is not None:
                    source.close()
            finally:
                limiter.release()


def _validate_range(start: int, length: int, size_bytes: int) -> None:
    if type(start) is not int or type(length) is not int:
        raise ValueError("Download range bounds must be integers")
    if start < 0 or length < 0 or start > size_bytes:
        raise ValueError("Download range bounds are invalid")
    if length > size_bytes - start:
        raise ValueError("Download range exceeds verified source size")


def _descriptor_identity(source: Any) -> _DescriptorIdentity:
    current = os.fstat(source.fileno())
    return _DescriptorIdentity(
        size_bytes=current.st_size,
        mtime_ns=current.st_mtime_ns,
        device=current.st_dev if hasattr(current, "st_dev") else None,
        inode=current.st_ino if hasattr(current, "st_ino") else None,
    )


def _persisted_descriptor_identity(
    persisted_member: DownloadManifestMember,
) -> _DescriptorIdentity:
    if persisted_member.device is None or persisted_member.inode is None:
        raise ArchiveManifestSourceChanged("manifest archive source is incomplete")
    return _DescriptorIdentity(
        size_bytes=persisted_member.size_bytes,
        mtime_ns=persisted_member.mtime_ns,
        device=persisted_member.device,
        inode=persisted_member.inode,
    )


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
        source_path = source_path_for_member(rom, member)
        with open_rom_stat(source_path) as source:
            current = source.stat()
    except Exception:
        return "SOURCE_CHANGED"
    if (
        current.st_size != evidence.size_bytes
        or current.st_mtime_ns != evidence.mtime_ns
    ):
        return "SOURCE_CHANGED"
    if evidence.device is not None and current.st_dev != evidence.device:
        return "SOURCE_CHANGED"
    if evidence.inode is not None and current.st_ino != evidence.inode:
        return "SOURCE_CHANGED"
    return "UNCHANGED_BY_LIGHT_CHECK"
