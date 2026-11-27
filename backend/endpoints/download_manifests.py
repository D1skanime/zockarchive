import asyncio
from collections.abc import Callable, Iterator
from pathlib import PurePosixPath
from typing import NoReturn
from urllib.parse import quote

from fastapi import HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from decorators.auth import protected_route
from endpoints.responses.download_manifest import (
    DownloadManifestComponentSchema,
    DownloadManifestCreateRequest,
    DownloadManifestMemberSchema,
)
from endpoints.responses.download_manifest_delivery import (
    DownloadManifestAttachmentSchema,
    DownloadManifestResponse,
)
from endpoints.responses.folder_download import (
    is_shared_download_eligible,
    is_shared_download_preparable,
)
from endpoints.roms import _close_zip_sources, _resolve_capability_cached_zip
from endpoints.roms.files import _mapped_http_error
from exceptions.storage_exceptions import StorageResolutionError
from exceptions.storage_read import MappedReadError
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_rom_visible
from handler.database import (
    db_download_manifest_handler,
    db_download_transfer_handler,
    db_rom_handler,
    db_storage_handler,
)
from handler.filesystem import fs_rom_handler
from handler.filesystem.pc_scan_inventory import InventoryIncomplete
from handler.filesystem.roms_handler import DownloadManifestTransferState, FSRomsHandler
from handler.filesystem.storage_resolver import normalize_relative_path
from handler.scan_folder_download import (
    ensure_shared_download_inventory,
    prepare_shared_download_inventory,
)
from handler.storage.read_context import MappingReadContext
from logger.logger import log
from models.download_manifest import DownloadManifest, DownloadManifestStatus
from utils.nginx import FileRedirectResponse
from utils.router import APIRouter

router = APIRouter()
__all__ = ["fs_rom_handler", "router"]

_NOT_FOUND = "Download manifest not found"
_MAX_U64 = 2**64 - 1
_STATE_ERRORS = {
    DownloadManifestStatus.EXPIRED: (status.HTTP_410_GONE, "manifest_expired"),
    DownloadManifestStatus.REVOKED: (status.HTTP_410_GONE, "manifest_revoked"),
    DownloadManifestStatus.SOURCE_CHANGED: (
        status.HTTP_409_CONFLICT,
        "manifest_source_changed",
    ),
}
_CREATE_ERROR_CODES = {
    "manifest components are unavailable": "manifest_components_unavailable",
    "manifest member selection is unavailable": "manifest_members_unavailable",
    "manifest member selection is empty": "manifest_members_empty",
    "manifest components need source members": "manifest_source_members_unavailable",
    "manifest member hash evidence is unavailable": "manifest_hash_evidence_unavailable",
    "manifest folder inventory is unavailable": "manifest_folder_inventory_unavailable",
    "PC component manifest source is unavailable": "manifest_source_unavailable",
    "PC component manifest source changed": "manifest_source_changed",
}


def _not_found() -> NoReturn:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=_NOT_FOUND)


def _manifest_create_rejected(rom_id: int, error: ValueError) -> NoReturn:
    """Expose a bounded cause only after the ROM visibility check has passed."""
    reason = str(error)
    log.warning("Download manifest rejected for visible ROM %s: %s", rom_id, reason)
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"code": _CREATE_ERROR_CODES.get(reason, "manifest_unavailable")},
    )


def _mapped_rom_relative_path(rom, mapping) -> str:
    """Derive one safe ROM path relative to its already-selected mapping."""
    try:
        relative_path = PurePosixPath(rom.full_path).relative_to(
            PurePosixPath(mapping.relative_path)
        )
    except ValueError:
        raise ValueError("manifest folder inventory is unavailable") from None
    return normalize_relative_path(relative_path.as_posix())


async def _prepare_shared_download_inventory(rom) -> None:
    """Bind legacy preparation to the active mapping before source inspection."""
    mapping = db_storage_handler.path_mapping(rom.platform_id, rom.full_path)
    MappingReadContext(mapping.id, mapping.version).validate()
    mapped_handler = FSRomsHandler.for_mapping(
        mapping, _mapped_rom_relative_path(rom, mapping)
    )
    await prepare_shared_download_inventory(rom, mapped_handler)


def _serialize(manifest: DownloadManifest) -> DownloadManifestResponse:
    components = sorted(manifest.components, key=lambda item: item.component_id)
    members = sorted(
        (member for component in components for member in component.members),
        key=lambda member: member.id,
    )
    return DownloadManifestResponse(
        id=manifest.id,
        created_at=manifest.created_at,
        expires_at=manifest.expires_at,
        components=[
            DownloadManifestComponentSchema(
                component_id=component.component_id,
                kind=component.component.kind.value,
            )
            for component in components
        ],
        members=[
            DownloadManifestMemberSchema(
                file_id=member.public_id,
                destination=member.destination,
                size=member.size_bytes,
                sha256=member.sha256,
                snapshot=member.snapshot,
                download=(
                    f"/api/download-manifests/{manifest.id}/files/{member.public_id}"
                ),
            )
            for member in members
        ],
        standard_delivery=DownloadManifestAttachmentSchema(
            download=f"/api/download-manifests/{manifest.id}/attachment"
        ),
    )


def _valid_or_error(manifest: DownloadManifest | None) -> DownloadManifest:
    if manifest is None:
        _not_found()
    if manifest.status is not DownloadManifestStatus.VALID:
        status_code, code = _STATE_ERRORS[manifest.status]
        raise HTTPException(status_code=status_code, detail={"code": code})
    return manifest


def _precondition_failed() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_412_PRECONDITION_FAILED,
        detail={"code": "snapshot_mismatch"},
    )


def _range_not_satisfiable(size: int) -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_416_RANGE_NOT_SATISFIABLE,
        headers={"Content-Range": f"bytes */{size}"},
    )


def _parse_u64(value: str) -> int:
    if not value or not value.isascii() or not value.isdecimal():
        raise ValueError
    parsed = int(value)
    if parsed > _MAX_U64:
        raise ValueError
    return parsed


def _transfer_range_bounds(value: str | None, size: int) -> tuple[int, int] | None:
    if value is None:
        return None
    if size < 0 or size > _MAX_U64 or not value.startswith("bytes="):
        _range_not_satisfiable(size)
    range_spec = value[6:]
    if "," in range_spec:
        _range_not_satisfiable(size)
    start_text, separator, end_text = range_spec.partition("-")
    if not separator or size == 0:
        _range_not_satisfiable(size)
    try:
        if start_text:
            start = _parse_u64(start_text)
            end = _parse_u64(end_text) if end_text else size - 1
        else:
            suffix = _parse_u64(end_text)
            if suffix == 0:
                raise ValueError
            start = max(size - suffix, 0)
            end = size - 1
    except ValueError:
        _range_not_satisfiable(size)
    if start >= size or end < start:
        _range_not_satisfiable(size)
    return start, min(end, size - 1)


def _attachment_disposition(destination: str) -> str:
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


def _lease_chunks(
    lease,
    start: int,
    length: int,
    on_complete: Callable[[], None] | None = None,
) -> Iterator[bytes]:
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


@protected_route(
    router.post,
    "/roms/{rom_id}/download-manifests",
    [Scope.ROMS_READ],
    status_code=status.HTTP_201_CREATED,
    response_model=DownloadManifestResponse,
)
async def create_download_manifest(
    request: Request, rom_id: int, payload: DownloadManifestCreateRequest
) -> DownloadManifestResponse | Response:
    rom = db_rom_handler.get_rom(rom_id)
    if rom is None:
        _not_found()
    assert_rom_visible(request, rom, not_found_detail=_NOT_FOUND)
    try:
        if payload.whole_folder is True:
            if is_shared_download_preparable(rom):
                await _prepare_shared_download_inventory(rom)
                rom = db_rom_handler.get_rom(rom.id)
                if rom is None:
                    raise ValueError("manifest folder inventory is unavailable")
            await ensure_shared_download_inventory(rom)
            if not is_shared_download_eligible(rom):
                raise ValueError("manifest folder inventory is unavailable")
            if payload.prepare_only:
                return Response(status_code=status.HTTP_204_NO_CONTENT)
        manifest = await asyncio.to_thread(
            db_download_manifest_handler.create_manifest,
            request.user.id,
            rom.id,
            payload.component_ids,
            archive_set_id=payload.archive_set_id,
            selected_member_ids=payload.selected_member_ids,
            whole_folder=payload.whole_folder is True,
        )
    except (InventoryIncomplete, OSError, StorageResolutionError):
        _manifest_create_rejected(
            rom.id, ValueError("manifest folder inventory is unavailable")
        )
    except ValueError as error:
        _manifest_create_rejected(rom.id, error)
    manifest = db_download_manifest_handler.get_manifest(manifest.id, request.user.id)
    return _serialize(_valid_or_error(manifest))


@protected_route(router.get, "/download-manifests/{manifest_id}", [Scope.ROMS_READ])
async def get_download_manifest(
    request: Request, manifest_id: str
) -> DownloadManifestResponse:
    manifest = db_download_manifest_handler.get_manifest(manifest_id, request.user.id)
    if manifest is None:
        _not_found()
    assert_rom_visible(request, manifest.rom, not_found_detail=_NOT_FOUND)
    return _serialize(_valid_or_error(manifest))


@protected_route(
    router.get,
    "/download-manifests/{manifest_id}/attachment",
    [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def get_download_manifest_attachment(
    request: Request, manifest_id: str
) -> Response:
    """Deliver selected manifest members as one mapping-bound ZIP attachment."""
    manifest = db_download_manifest_handler.get_manifest(manifest_id, request.user.id)
    if manifest is None:
        _not_found()
    assert_rom_visible(request, manifest.rom, not_found_detail=_NOT_FOUND)
    manifest = _valid_or_error(manifest)
    try:
        sources = db_download_manifest_handler.preflight_manifest_members(manifest)
    except MappedReadError as error:
        raise _mapped_http_error(error) from None
    except (OSError, StorageResolutionError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail={"code": "source_changed"},
        ) from None

    try:
        redirect_path = await _resolve_capability_cached_zip(
            f"manifest-{manifest.id}",
            sources,
            log_label=f"download manifest {manifest.id}",
        )
    finally:
        _close_zip_sources(sources)
    if redirect_path is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "zip_generation_failed"},
        )
    return FileRedirectResponse(
        download_path=redirect_path,
        filename=f"{manifest.rom.fs_name}.zip",
    )


@protected_route(
    router.get,
    "/download-manifests/{manifest_id}/files/{public_id}",
    [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def get_download_manifest_member(
    request: Request,
    manifest_id: str,
    public_id: str,
    transfer_id: str | None = Query(default=None, min_length=36, max_length=36),
    item_id: int | None = Query(default=None, gt=0),
) -> StreamingResponse:
    """Stream one verified immutable manifest member without archive packaging."""
    persisted_member = db_download_manifest_handler.get_transfer_manifest_member(
        manifest_id, request.user.id, public_id
    )
    if persisted_member is None:
        _not_found()

    manifest = persisted_member.component.manifest
    assert_rom_visible(request, manifest.rom, not_found_detail=_NOT_FOUND)
    _valid_or_error(manifest)

    if (transfer_id is None) != (item_id is None):
        _not_found()
    attributed = None
    if transfer_id is not None and item_id is not None:
        attributed = db_download_transfer_handler.get_attributed_item(
            transfer_id,
            request.user.id,
            manifest_id,
            persisted_member.id,
            item_id,
        )
        if attributed is None:
            _not_found()

    def mark_attributed_stale() -> None:
        if transfer_id is None or item_id is None:
            return
        try:
            db_download_transfer_handler.mark_stale(
                transfer_id,
                request.user.id,
                item_id,
                status.HTTP_412_PRECONDITION_FAILED,
            )
        except ValueError:
            # The transfer may have reached a terminal state while the stream
            # request was being validated.
            return

    range_header = request.headers.get("range")
    if_match = request.headers.get("if-match")
    if if_match is not None and if_match != persisted_member.snapshot:
        mark_attributed_stale()
        _precondition_failed()
    if range_header is not None and if_match is None:
        mark_attributed_stale()
        _precondition_failed()
    bounds = _transfer_range_bounds(range_header, persisted_member.size_bytes)

    result = await db_download_manifest_handler.filesystem_handler_for_rom(
        manifest.rom
    ).open_verified_download_manifest_member(manifest.rom, persisted_member)
    if result.state is not DownloadManifestTransferState.READY or result.lease is None:
        mark_attributed_stale()
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail={"code": "source_changed"},
        )

    lease = result.lease
    if (
        lease.size_bytes != persisted_member.size_bytes
        or lease.snapshot != persisted_member.snapshot
    ):
        lease.close()
        mark_attributed_stale()
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail={"code": "source_changed"},
        )

    start, end = bounds if bounds is not None else (0, max(lease.size_bytes - 1, 0))
    content_length = end - start + 1 if lease.size_bytes else 0
    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "Content-Disposition": _attachment_disposition(persisted_member.destination),
    }
    response_status = status.HTTP_200_OK
    if bounds is not None:
        response_status = status.HTTP_206_PARTIAL_CONTENT
        headers["Content-Range"] = f"bytes {start}-{end}/{lease.size_bytes}"

    on_complete = None
    if attributed is not None and bounds is None:
        assert transfer_id is not None and item_id is not None

        def on_complete():
            return db_download_transfer_handler.mark_served(
                transfer_id, request.user.id, item_id
            )

    return StreamingResponse(
        _lease_chunks(lease, start, content_length, on_complete),
        status_code=response_status,
        media_type="application/octet-stream",
        headers=headers,
        background=BackgroundTask(lease.close),
    )
