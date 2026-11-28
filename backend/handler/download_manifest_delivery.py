from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import Literal, Protocol, cast
from urllib.parse import quote

from fastapi import HTTPException, Response, status

from exceptions.storage_exceptions import StorageResolutionError
from exceptions.storage_read import MappedReadError
from handler.filesystem import storage_composition
from handler.filesystem.storage_access import (
    OwnedDirectory,
    OwnedReplace,
    open_owned_access,
)
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation
from models.download_manifest import DownloadManifest
from models.rom import RomComponentKind
from utils.nginx import FileRedirectResponse
from utils.zip_cache import (
    AuthorizedZipSource,
    get_cache_key,
    get_cached_zip,
    get_zip_redirect_path,
    resolve_cached_zip,
)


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
) -> Response:
    """Map ZIP source failures and delivery outcomes to the established response."""
    try:
        sources = preflight.preflight_manifest_members(manifest)
    except MappedReadError as error:
        raise mapped_http_error(error) from None
    except (OSError, StorageResolutionError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail={"code": "source_changed"},
        ) from None
    redirect_path = await resolve_manifest_attachment(manifest, sources)
    if redirect_path is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "zip_generation_failed"},
        )
    return FileRedirectResponse(
        download_path=redirect_path,
        filename=f"{manifest.rom.fs_name}.zip",
    )


async def resolve_manifest_attachment(
    manifest: DownloadManifest, sources: list[AuthorizedZipSource]
) -> Path | None:
    """Resolve a manifest ZIP while retaining ownership of opened sources."""
    try:
        return await _resolve_manifest_cached_zip(
            f"manifest-{manifest.id}",
            sources,
            log_label=f"download manifest {manifest.id}",
        )
    finally:
        for source in sources:
            source.access.close()


async def _resolve_manifest_cached_zip(
    namespace: str, sources: list[AuthorizedZipSource], *, log_label: str
) -> Path | None:
    entries = [source.entry for source in sources]
    cache = storage_composition.owned[OwnedStorageKind.CACHE]
    try:
        with cast(
            OwnedDirectory,
            open_owned_access(cache, StorageOperation.MKDIR, namespace),
        ) as directory:
            directory.mkdir()
    except Exception:  # nosec B110
        pass
    cache_key = get_cache_key(namespace, entries)
    if get_cached_zip(namespace, cache_key) is not None:
        return get_zip_redirect_path(namespace, cache_key)
    with ExitStack() as stack:
        destination = cast(
            OwnedReplace,
            stack.enter_context(
                open_owned_access(
                    cache,
                    StorageOperation.OVERWRITE,
                    f"{namespace}/{cache_key}.zip",
                )
            ),
        )
        return await resolve_cached_zip(
            namespace,
            sources,
            destination,
            log_label=log_label,
        )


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
