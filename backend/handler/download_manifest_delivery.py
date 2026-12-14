from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import suppress
from typing import Literal, Protocol
from urllib.parse import quote

from fastapi import HTTPException, Response, status
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from exceptions.storage_exceptions import StorageResolutionError
from exceptions.storage_read import MappedReadError
from handler.filesystem.download_manifest_transfer import (
    DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM,
    DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION,
    DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
    ArchiveManifestSourceChanged,
    DownloadManifestTransferState,
)
from models.download_manifest import DownloadManifest, DownloadManifestMember
from models.rom import RomComponentKind
from utils.deterministic_zip64 import (
    DeterministicZipEntry,
    DeterministicZipLayout,
    archive_etag,
    iter_archive_interval_segments,
)
from utils.streaming_zip import stream_authorized_zip
from utils.zip_cache import AuthorizedZipSource


class ManifestZipPreflight(Protocol):
    def preflight_manifest_members(
        self, manifest: DownloadManifest
    ) -> list[AuthorizedZipSource]: ...

    def preflight_archive_manifest_members(
        self, manifest: DownloadManifest
    ) -> None: ...

    def filesystem_handler_for_rom(self, rom): ...

    def invalidate_archive_representation(
        self, manifest_id: str, user_id: int
    ) -> bool: ...


def manifest_standard_delivery_source_kind(
    manifest: DownloadManifest,
) -> Literal["file", "folder"]:
    """Expose the source form recorded by the selected manifest components.

    The inventory pipeline persists ``single-file-download`` exclusively for
    a genuine regular-file source. Every other selected neutral folder
    component denotes a directory inventory and must retain destinations even
    when the user selected only one member.
    """
    folder_components = [
        item.component
        for item in manifest.components
        if item.component.kind is RomComponentKind.FOLDER
    ]
    if not folder_components or all(
        component.relative_path == "single-file-download"
        for component in folder_components
    ):
        return "file"
    return "folder"


async def manifest_attachment_response(
    manifest: DownloadManifest,
    preflight: ManifestZipPreflight,
    mapped_http_error: Callable[[MappedReadError], HTTPException],
    range_header: str | None = None,
    if_range: str | None = None,
    if_match: str | None = None,
) -> Response:
    """Serve one lifecycle-bound attachment representation or the legacy stream.

    Incomplete representation evidence never falls back, since mixing its bytes
    with the forward-only stream would violate the immutable snapshot contract.
    """
    if _has_no_archive_representation(manifest):
        return _legacy_attachment_response(
            manifest, preflight, mapped_http_error, range_header
        )
    try:
        layout, members = _persisted_archive_layout(manifest)
        await _preflight_archive_sources(manifest, preflight)
    except (MappedReadError, OSError, StorageResolutionError, ValueError):
        _precondition_failed()

    etag = f'"{manifest.archive_etag}"'
    if if_match is not None and if_match != etag:
        _precondition_failed()
    if range_header is None or (if_range is not None and if_range != etag):
        start, end, response_status = 0, layout.content_length - 1, status.HTTP_200_OK
    else:
        start, end = _single_range_bounds(range_header, layout.content_length)
        response_status = status.HTTP_206_PARTIAL_CONTENT

    content_length = end - start + 1
    headers = _attachment_headers(manifest, etag, content_length)
    if response_status == status.HTTP_206_PARTIAL_CONTENT:
        headers["Content-Range"] = f"bytes {start}-{end}/{layout.content_length}"
    return StreamingResponse(
        _archive_attachment_stream(manifest, preflight, layout, members, start, end),
        status_code=response_status,
        media_type="application/zip",
        headers=headers,
    )


def _legacy_attachment_response(
    manifest: DownloadManifest,
    preflight: ManifestZipPreflight,
    mapped_http_error: Callable[[MappedReadError], HTTPException],
    range_header: str | None,
) -> Response:
    if range_header is not None:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail={"code": "streamed_archive_range_unsupported"},
        )
    try:
        sources = preflight.preflight_manifest_members(manifest)
    except MappedReadError as error:
        raise mapped_http_error(error) from None
    except (OSError, StorageResolutionError, ValueError):
        _precondition_failed()
    return StreamingResponse(
        manifest_attachment_stream(sources),
        media_type="application/zip",
        headers={
            "Content-Disposition": manifest_attachment_disposition(
                f"{manifest.rom.fs_name}.zip"
            ),
            "Accept-Ranges": "none",
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
        background=BackgroundTask(close_manifest_sources, sources),
    )


def _has_no_archive_representation(manifest: DownloadManifest) -> bool:
    """Keep older or incomplete evidence on the forward-only attachment path."""
    return (
        not manifest.archive_etag
        or manifest.archive_member_count is None
        or manifest.archive_total_size_bytes is None
        or manifest.block_hash_algorithm != DOWNLOAD_MANIFEST_BLOCK_HASH_ALGORITHM
        or manifest.block_hash_revision != DOWNLOAD_MANIFEST_BLOCK_HASH_REVISION
        or manifest.block_size_bytes != DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
    )


def _persisted_archive_layout(
    manifest: DownloadManifest,
) -> tuple[DeterministicZipLayout, dict[int, DownloadManifestMember]]:
    if (
        not manifest.archive_etag
        or manifest.archive_total_size_bytes is None
        or manifest.archive_member_count is None
        or not manifest.archive_generation_binding
    ):
        raise ValueError("manifest archive representation is unavailable")
    members = {
        member.id: member
        for component in manifest.components
        for member in component.members
    }
    entries = manifest.archive_entries
    if len(entries) != manifest.archive_member_count or len(entries) != len(members):
        raise ValueError("manifest archive representation is unavailable")
    try:
        layout = DeterministicZipLayout.from_entries(
            manifest.archive_format_revision or "",
            [
                DeterministicZipEntry(
                    ordinal=entry.ordinal,
                    destination=members[entry.download_manifest_member_id].destination,
                    size_bytes=entry.data_length,
                    crc32=entry.crc32,
                )
                for entry in entries
            ],
        )
    except (KeyError, ValueError) as error:
        raise ValueError("manifest archive representation is unavailable") from error
    if (
        layout.content_length != manifest.archive_total_size_bytes
        or archive_etag(layout, manifest.archive_generation_binding)
        != manifest.archive_etag
        or any(
            entry.data_length != planned.data_length
            or entry.local_header_offset != planned.local_header_offset
            or entry.data_offset != planned.data_offset
            or entry.central_directory_offset != planned.central_directory_offset
            or entry.central_directory_length != len(planned.central_record)
            for entry, planned in zip(entries, layout.entries, strict=True)
        )
    ):
        raise ValueError("manifest archive representation is unavailable")
    return layout, members


async def _preflight_archive_sources(
    manifest: DownloadManifest, preflight: ManifestZipPreflight
) -> None:
    """Await sequential blocking admission before publishing attachment headers.

    The synchronous preflight owns each mapped descriptor only until the member
    check completes. Shielding its worker means cancellation waits for that
    ownership to finish, so an aborted request cannot outlive an open descriptor.
    """
    worker = asyncio.create_task(
        asyncio.to_thread(preflight.preflight_archive_manifest_members, manifest)
    )
    try:
        await asyncio.shield(worker)
    except asyncio.CancelledError:
        with suppress(Exception):
            await worker
        raise


async def _archive_attachment_stream(
    manifest: DownloadManifest,
    preflight: ManifestZipPreflight,
    layout: DeterministicZipLayout,
    members: dict[int, DownloadManifestMember],
    start: int,
    end: int,
) -> AsyncIterator[bytes]:
    filesystem = preflight.filesystem_handler_for_rom(manifest.rom)
    members_by_destination = {member.destination: member for member in members.values()}

    def invalidate() -> None:
        preflight.invalidate_archive_representation(manifest.id, manifest.user_id)

    for segment in iter_archive_interval_segments(layout, start, end):
        if isinstance(segment, bytes):
            yield segment
            continue
        entry, relative_start, length = segment
        member = members_by_destination.get(entry.destination)
        if member is None:
            invalidate()
            raise ArchiveManifestSourceChanged("manifest archive source changed")
        result = await filesystem.open_verified_archive_manifest_member(
            manifest.rom, member, invalidate
        )
        if (
            result.state is not DownloadManifestTransferState.READY
            or result.lease is None
        ):
            invalidate()
            raise ArchiveManifestSourceChanged("manifest archive source changed")
        async for chunk in result.lease.iter_verified_chunks(relative_start, length):
            yield chunk


async def verified_manifest_chunks(
    lease,
    start: int,
    length: int,
    on_complete: Callable[[], None] | None = None,
    on_incomplete: Callable[[], None] | None = None,
) -> AsyncIterator[bytes]:
    """Stream a direct original or raw part after each source block verifies.

    A successful HTTP setup is deliberately not treated as source proof. The
    lease reopens, bounds and hashes every intersecting evidence block before
    yielding its requested slice.
    """
    completed = False
    try:
        async for chunk in lease.iter_verified_chunks(start, length):
            yield chunk
        completed = True
    except ArchiveManifestSourceChanged:
        if on_incomplete is not None:
            try:
                on_incomplete()
            except ValueError:
                pass
        raise
    finally:
        lease.close()
        if completed and on_complete is not None:
            try:
                on_complete()
            except ValueError:
                pass


def _attachment_headers(
    manifest: DownloadManifest, etag: str, content_length: int
) -> dict[str, str]:
    return {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-store",
        "Content-Disposition": manifest_attachment_disposition(
            f"{manifest.rom.fs_name}.zip"
        ),
        "Content-Length": str(content_length),
        "ETag": etag,
        "X-Accel-Buffering": "no",
    }


def _single_range_bounds(value: str, size: int) -> tuple[int, int]:
    if size <= 0 or not value.startswith("bytes=") or "," in value:
        _range_not_satisfiable(size)
    start_text, separator, end_text = value[6:].partition("-")
    if not separator:
        _range_not_satisfiable(size)
    if start_text:
        if not start_text.isascii() or not start_text.isdecimal():
            _range_not_satisfiable(size)
        if end_text and (not end_text.isascii() or not end_text.isdecimal()):
            _range_not_satisfiable(size)
        start = int(start_text)
        end = int(end_text) if end_text else size - 1
    else:
        if not end_text.isascii() or not end_text.isdecimal():
            _range_not_satisfiable(size)
        suffix = int(end_text)
        if suffix == 0:
            _range_not_satisfiable(size)
        start = max(size - suffix, 0)
        end = size - 1
    if start >= size or end < start:
        _range_not_satisfiable(size)
    return start, min(end, size - 1)


def _range_not_satisfiable(size: int) -> None:
    raise HTTPException(
        status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
        headers={"Content-Range": f"bytes */{size}"},
    )


def _precondition_failed() -> None:
    raise HTTPException(
        status_code=status.HTTP_412_PRECONDITION_FAILED,
        detail={"code": "snapshot_mismatch"},
    )


def manifest_attachment_stream(
    sources: list[AuthorizedZipSource],
) -> AsyncIterator[bytes]:
    """Keep preflight capabilities open until the ZIP response is exhausted."""
    return stream_authorized_zip(sources)


def close_manifest_sources(sources: list[AuthorizedZipSource]) -> None:
    """Release preflight capabilities if response setup or streaming terminates."""
    for source in sources:
        source.access.close()


def manifest_attachment_disposition(destination: str) -> str:
    """Build a safe attachment header from a persisted member destination."""
    filename = destination.rsplit("/", maxsplit=1)[-1]
    if not filename or any(ord(character) < 32 for character in filename):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Download manifest source is unavailable",
        )
    fallback = filename.encode("ascii", errors="ignore").decode("ascii") or "download"
    fallback = fallback.replace("\\", "\\\\").replace('"', '\\"')
    return (
        f'attachment; filename="{fallback}"; '
        f"filename*=UTF-8''{quote(filename, safe='')}"
    )


def original_file_range(
    range_header: str | None,
    if_range: str | None,
    if_match: str | None,
    *,
    size_bytes: int,
    etag: str,
) -> tuple[int, int] | None:
    """Apply request preconditions before exposing one original representation.

    Manifest snapshots are quoted strong entity-tags derived from the immutable
    member evidence.  A native browser normally sends no ``If-Match`` header;
    if it does, the request must still fail before any source descriptor opens.
    A stale ``If-Range`` deliberately falls back to the current complete
    representation, so a downloader cannot splice old and current bytes.
    """
    if if_match is not None and not _if_match_matches(if_match, etag):
        _precondition_failed()
    if range_header is None or (if_range is not None and if_range != etag):
        return None
    return _single_range_bounds(range_header, size_bytes)


def original_file_headers(
    destination: str,
    etag: str,
    size_bytes: int,
    bounds: tuple[int, int] | None,
) -> tuple[dict[str, str], int, int, int]:
    """Build integer-safe headers for one unchanged original-file response."""
    start, end = bounds if bounds is not None else (0, max(size_bytes - 1, 0))
    content_length = end - start + 1 if size_bytes else 0
    headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "no-store",
        "Content-Disposition": manifest_attachment_disposition(destination),
        "Content-Length": str(content_length),
        "ETag": etag,
        "X-Accel-Buffering": "no",
    }
    response_status = status.HTTP_200_OK
    if bounds is not None:
        response_status = status.HTTP_206_PARTIAL_CONTENT
        headers["Content-Range"] = f"bytes {start}-{end}/{size_bytes}"
    return headers, response_status, start, content_length


def _if_match_matches(condition: str, etag: str) -> bool:
    """Match only the current strong validator or RFC's wildcard condition."""
    return any(candidate.strip() in {"*", etag} for candidate in condition.split(","))


def lease_manifest_chunks(
    lease,
    start: int,
    length: int,
    on_complete: Callable[[], None] | None = None,
    on_incomplete: Callable[[], None] | None = None,
) -> Iterator[bytes]:
    """Close a manifest lease and mark a completed full transfer once."""
    completed = False
    try:
        yield from lease.iter_chunks(start, length)
        completed = True
    except ArchiveManifestSourceChanged:
        if on_incomplete is not None:
            try:
                on_incomplete()
            except ValueError:
                pass
        raise
    finally:
        lease.close()
        if completed and on_complete is not None:
            try:
                on_complete()
            except ValueError:
                pass
