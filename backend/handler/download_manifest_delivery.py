from __future__ import annotations

from collections.abc import AsyncIterator, Callable, Iterator
from typing import Literal, Protocol
from urllib.parse import quote

from fastapi import HTTPException, Response, status
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from exceptions.storage_exceptions import StorageResolutionError
from exceptions.storage_read import MappedReadError
from models.download_manifest import DownloadManifest
from models.rom import RomComponentKind
from utils.streaming_zip import stream_authorized_zip
from utils.zip_cache import AuthorizedZipSource


class ManifestZipPreflight(Protocol):
    def preflight_manifest_members(
        self, manifest: DownloadManifest
    ) -> list[AuthorizedZipSource]: ...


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
) -> Response:
    """Stream one authorized ZIP attachment after its manifest preflight."""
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
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail={"code": "source_changed"},
        ) from None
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


def lease_manifest_chunks(
    lease,
    start: int,
    length: int,
    on_complete: Callable[[], None] | None = None,
) -> Iterator[bytes]:
    """Close a manifest lease and mark a completed full transfer once."""
    completed = False
    try:
        yield from lease.iter_chunks(start, length)
        completed = True
    finally:
        lease.close()
        if completed and on_complete is not None:
            try:
                on_complete()
            except ValueError:
                pass
