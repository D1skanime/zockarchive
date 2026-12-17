"""Block-verified archive delivery for deterministic manifest ZIP ranges."""

import asyncio
import hashlib
import os
from collections.abc import AsyncIterator, Callable
from contextlib import suppress
from dataclasses import dataclass
from typing import Any, cast

from models.download_manifest import DownloadManifestBlockDigest, DownloadManifestMember
from models.download_source_version import DownloadSourceVersionBlockDigest
from models.rom import Rom
from utils.rate_limiter import ConcurrencyLimiter

from .download_manifest_evidence import (
    DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
    descriptor_identity,
    persisted_descriptor_identity,
)


class ArchiveManifestSourceChanged(ValueError):
    """Stop an archive interval when its captured source evidence changes."""


@dataclass
class ArchiveManifestTransferLease:
    """Produce verified archive blocks without retaining mutable source handles."""

    size_bytes: int
    _rom: Rom
    _persisted_member: DownloadManifestMember
    _open_source: Callable[[Rom, DownloadManifestMember], tuple[Any, int, str]]
    _limiter: ConcurrencyLimiter
    _invalidate_representation: Callable[[], None]

    @property
    def snapshot(self) -> str:
        """Expose the immutable member validator used by direct delivery."""
        return self._persisted_member.snapshot

    def close(self) -> None:
        """Keep the common verified lease API free of retained descriptors.

        Every block opens and closes its mapped descriptor in the worker, so a
        response cancellation has no long-lived source handle to release.
        """
        return None

    async def iter_verified_chunks(
        self, start: int, length: int
    ) -> AsyncIterator[bytes]:
        """Yield exact requested slices from fully verified bounded buffers."""
        _validate_range(start, length, self.size_bytes)
        blocks = _intersecting_archive_blocks(self._persisted_member, start, length)
        queue: asyncio.Queue[bytes | BaseException | object] = asyncio.Queue(maxsize=1)
        end = object()

        async def produce() -> None:
            try:
                for block, slice_start, slice_length in blocks:
                    await self._limiter.acquire()
                    try:
                        verified = await _verified_archive_block_off_loop(
                            self._open_source, self._rom, self._persisted_member, block
                        )
                    finally:
                        self._limiter.release()
                    await queue.put(verified[slice_start : slice_start + slice_length])
            except asyncio.CancelledError:
                raise
            except BaseException as error:
                await queue.put(error)
            finally:
                task = asyncio.current_task()
                if task is None or not task.cancelling():
                    await queue.put(end)

        producer = asyncio.create_task(produce())
        try:
            while True:
                item = await queue.get()
                if item is end:
                    break
                if isinstance(item, BaseException):
                    self._invalidate_representation()
                    raise ArchiveManifestSourceChanged(
                        "manifest archive source changed"
                    ) from item
                yield cast(bytes, item)
        except (asyncio.CancelledError, GeneratorExit):
            raise
        except BaseException:
            self._invalidate_representation()
            raise
        finally:
            if not producer.done():
                producer.cancel()
            with suppress(asyncio.CancelledError, ArchiveManifestSourceChanged):
                await producer


@dataclass(frozen=True)
class ArchiveManifestTransferResult:
    """Archive-specific result that retains descriptor identity until completion."""

    state: Any
    lease: ArchiveManifestTransferLease | None = None


async def open_verified_archive_manifest_member(
    rom: Rom,
    persisted_member: DownloadManifestMember,
    *,
    open_source: Callable[[Rom, DownloadManifestMember], tuple[Any, int, str]],
    limiter: ConcurrencyLimiter,
    invalidate_representation: Callable[[], None],
    ready_state: Any,
    changed_state: Any
) -> ArchiveManifestTransferResult:
    """Create lazy archive transfer after the caller admitted the manifest."""
    try:
        lease = ArchiveManifestTransferLease(
            persisted_member.size_bytes,
            rom,
            persisted_member,
            open_source,
            limiter,
            invalidate_representation,
        )
        return ArchiveManifestTransferResult(ready_state, lease)
    except Exception:
        invalidate_representation()
        return ArchiveManifestTransferResult(changed_state)


async def _verified_archive_block_off_loop(
    open_source: Callable[[Rom, DownloadManifestMember], tuple[Any, int, str]],
    rom: Rom,
    persisted_member: DownloadManifestMember,
    block: DownloadManifestBlockDigest,
) -> bytes:
    worker = asyncio.create_task(
        asyncio.to_thread(
            _read_verified_archive_block, open_source, rom, persisted_member, block
        )
    )
    try:
        return await asyncio.shield(worker)
    except asyncio.CancelledError:
        with suppress(Exception):
            await worker
        raise


def _read_verified_archive_block(
    open_source: Callable[[Rom, DownloadManifestMember], tuple[Any, int, str]],
    rom: Rom,
    persisted_member: DownloadManifestMember,
    block: DownloadManifestBlockDigest,
) -> bytes:
    source = None
    try:
        source, size_bytes, snapshot = open_source(rom, persisted_member)
        if (
            size_bytes != persisted_member.size_bytes
            or snapshot != persisted_member.snapshot
        ):
            raise ArchiveManifestSourceChanged("manifest archive source changed")
        if descriptor_identity(source) != persisted_descriptor_identity(
            persisted_member
        ):
            raise ArchiveManifestSourceChanged("manifest archive source changed")
        os.lseek(
            source.fileno(),
            block.ordinal * DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
            os.SEEK_SET,
        )
        remaining, buffer = block.byte_length, bytearray()
        while remaining:
            chunk = os.read(source.fileno(), remaining)
            if not chunk:
                raise ArchiveManifestSourceChanged(
                    "manifest archive source ended during block read"
                )
            buffer.extend(chunk)
            remaining -= len(chunk)
        verified = bytes(buffer)
        if hashlib.sha256(verified).hexdigest() != block.sha256:
            raise ArchiveManifestSourceChanged("manifest archive block digest changed")
        return verified
    except ArchiveManifestSourceChanged:
        raise
    except Exception as error:
        raise ArchiveManifestSourceChanged(
            "manifest archive source read failed"
        ) from error
    finally:
        if source is not None:
            source.close()


def _intersecting_archive_blocks(
    persisted_member: DownloadManifestMember, start: int, length: int
) -> list[
    tuple[DownloadSourceVersionBlockDigest | DownloadManifestBlockDigest, int, int]
]:
    _validate_range(start, length, persisted_member.size_bytes)
    if length == 0:
        return []
    expected_count = (
        persisted_member.size_bytes + DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES - 1
    ) // DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
    blocks = (
        persisted_member.source_version.block_digests
        if persisted_member.source_version is not None
        else persisted_member.block_digests
    )
    if len(blocks) != expected_count:
        raise ArchiveManifestSourceChanged("manifest archive block index is incomplete")
    last = start + length
    result: list[
        tuple[DownloadSourceVersionBlockDigest | DownloadManifestBlockDigest, int, int]
    ] = []
    for ordinal, block in enumerate(blocks):
        block_start = ordinal * DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
        expected_length = min(
            DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
            persisted_member.size_bytes - block_start,
        )
        if (
            block.ordinal != ordinal
            or block.byte_length != expected_length
            or len(block.sha256) != 64
            or any(character not in "0123456789abcdef" for character in block.sha256)
        ):
            raise ArchiveManifestSourceChanged(
                "manifest archive block index is invalid"
            )
        intersection_start, intersection_end = max(start, block_start), min(
            last, block_start + block.byte_length
        )
        if intersection_start < intersection_end:
            result.append(
                (
                    block,
                    intersection_start - block_start,
                    intersection_end - intersection_start,
                )
            )
    if sum(item[2] for item in result) != length:
        raise ArchiveManifestSourceChanged("manifest archive block index has a hole")
    return result


def _validate_range(start: int, length: int, size_bytes: int) -> None:
    if type(start) is not int or type(length) is not int:
        raise ValueError("Download range bounds must be integers")
    if start < 0 or length < 0 or start > size_bytes:
        raise ValueError("Download range bounds are invalid")
    if length > size_bytes - start:
        raise ValueError("Download range exceeds verified source size")
