"""Direct-stream transfer mechanics and the public manifest transfer facade."""

import asyncio
import os
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from models.download_manifest import DownloadManifestMember
from models.rom import Rom
from utils.rate_limiter import ConcurrencyLimiter

from . import download_manifest_archive_transfer as _archive_transfer
from . import download_manifest_evidence as _evidence

# Keep the established import surface while placing capture and archive work in
# focused modules. Callers outside this leaf still import these public names.
ArchiveManifestSourceChanged = _archive_transfer.ArchiveManifestSourceChanged
ArchiveManifestTransferLease = _archive_transfer.ArchiveManifestTransferLease
ArchiveManifestTransferResult = _archive_transfer.ArchiveManifestTransferResult
DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM = (
    _evidence.DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM
)
DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION = _evidence.DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION
DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES = _evidence.DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
DownloadManifestBlockEvidence = _evidence.DownloadManifestBlockEvidence
DownloadManifestMemberEvidence = _evidence.DownloadManifestMemberEvidence
capture_download_manifest_member = _evidence.capture_download_manifest_member
download_manifest_snapshot = _evidence.download_manifest_snapshot
light_revalidate_download_manifest_member = (
    _evidence.light_revalidate_download_manifest_member
)
open_verified_download_manifest_member_source = (
    _evidence.open_verified_download_manifest_member_source
)


class DownloadManifestTransferState(StrEnum):
    READY = "ready"
    SOURCE_CHANGED = "source_changed"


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
        _validate_range(start, length, self.size_bytes)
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


@dataclass(frozen=True)
class DownloadManifestTransferResult:
    state: DownloadManifestTransferState
    lease: DownloadManifestTransferLease | None = None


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
        lease_transferred = True
        return DownloadManifestTransferResult(
            DownloadManifestTransferState.READY,
            DownloadManifestTransferLease(size_bytes, snapshot, source, limiter),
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
            DownloadManifestTransferState.SOURCE_CHANGED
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
    """Create a lazy block-verified archive member transfer."""
    return await _archive_transfer.open_verified_archive_manifest_member(
        rom,
        persisted_member,
        open_source=open_source,
        limiter=limiter,
        invalidate_representation=invalidate_representation,
        ready_state=DownloadManifestTransferState.READY,
        changed_state=DownloadManifestTransferState.SOURCE_CHANGED,
    )


def _validate_range(start: int, length: int, size_bytes: int) -> None:
    if type(start) is not int or type(length) is not int:
        raise ValueError("Download range bounds must be integers")
    if start < 0 or length < 0 or start > size_bytes:
        raise ValueError("Download range bounds are invalid")
    if length > size_bytes - start:
        raise ValueError("Download range exceeds verified source size")
