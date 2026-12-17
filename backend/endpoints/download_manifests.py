import asyncio

from fastapi import HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask

from decorators.auth import protected_route
from endpoints.download_manifest_http import (
    _NOT_FOUND,
)
from endpoints.download_manifest_http import not_found as _not_found
from endpoints.download_manifest_http import precondition_failed as _precondition_failed
from endpoints.download_manifest_http import (
    prepare_shared_download_inventory_if_needed,
)
from endpoints.download_manifest_http import (
    reject_manifest_create as _manifest_create_rejected,
)
from endpoints.download_manifest_http import (
    transfer_range_bounds as _transfer_range_bounds,
)
from endpoints.download_manifest_http import valid_manifest_or_error as _valid_or_error
from endpoints.download_manifest_serialization import (
    serialize_download_manifest as _serialize,
)
from endpoints.responses.download_manifest import DownloadManifestCreateRequest
from endpoints.responses.download_manifest_delivery import DownloadManifestResponse
from endpoints.responses.folder_download import is_shared_download_eligible
from endpoints.roms.files import _mapped_http_error
from exceptions.storage_exceptions import StorageResolutionError
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_rom_visible
from handler.database import (
    db_download_manifest_handler,
    db_download_transfer_handler,
    db_rom_handler,
)
from handler.download_manifest_delivery import (
    manifest_attachment_disposition,
    manifest_attachment_response,
    original_file_range,
    verified_manifest_chunks,
)
from handler.download_manifest_original import original_file_headers
from handler.filesystem import fs_rom_handler
from handler.filesystem.pc_scan_inventory import InventoryIncomplete
from handler.filesystem.roms_handler import DownloadManifestTransferState
from handler.scan_folder_download import ensure_shared_download_inventory
from models.download_manifest_order import DownloadManifestPlanEntryKind
from utils.router import APIRouter

router = APIRouter()
__all__ = ["fs_rom_handler", "router"]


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
            if await prepare_shared_download_inventory_if_needed(rom):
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
    return await manifest_attachment_response(
        manifest,
        db_download_manifest_handler,
        _mapped_http_error,
        range_header=request.headers.get("range"),
        if_range=request.headers.get("if-range"),
        if_match=request.headers.get("if-match"),
    )


async def _download_manifest_member_response(
    request: Request,
    manifest_id: str,
    public_id: str,
    transfer_id: str | None = Query(default=None, min_length=36, max_length=36),
    item_id: int | None = Query(default=None, gt=0),
    *,
    head_only: bool = False,
) -> Response:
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
    try:
        bounds = original_file_range(
            range_header,
            request.headers.get("if-range"),
            request.headers.get("if-match"),
            size_bytes=persisted_member.size_bytes,
            etag=persisted_member.snapshot,
        )
    except HTTPException:
        mark_attributed_stale()
        raise

    def mark_source_changed() -> None:
        db_download_manifest_handler.mark_manifest_source_changed(
            manifest.id, request.user.id
        )

    result = await db_download_manifest_handler.filesystem_handler_for_rom(
        manifest.rom
    ).open_verified_download_manifest_member(
        manifest.rom, persisted_member, mark_source_changed
    )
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

    headers, response_status, start, content_length = original_file_headers(
        persisted_member.destination,
        persisted_member.snapshot,
        lease.size_bytes,
        bounds,
    )

    on_complete = None
    if attributed is not None and bounds is None:
        assert transfer_id is not None and item_id is not None

        def on_complete():
            return db_download_transfer_handler.mark_served(
                transfer_id, request.user.id, item_id
            )

    def on_incomplete():
        mark_source_changed()
        mark_attributed_stale()

    if head_only:
        lease.close()
        return Response(status_code=response_status, headers=headers)

    return StreamingResponse(
        verified_manifest_chunks(
            lease,
            start,
            content_length,
            on_complete,
            on_incomplete,
        ),
        status_code=response_status,
        media_type="application/octet-stream",
        headers=headers,
        background=BackgroundTask(lease.close),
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
) -> Response:
    """Stream one verified immutable original-file representation."""
    return await _download_manifest_member_response(
        request, manifest_id, public_id, transfer_id, item_id
    )


@protected_route(
    router.head,
    "/download-manifests/{manifest_id}/files/{public_id}",
    [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def head_download_manifest_member(
    request: Request,
    manifest_id: str,
    public_id: str,
    transfer_id: str | None = Query(default=None, min_length=36, max_length=36),
    item_id: int | None = Query(default=None, gt=0),
) -> Response:
    """Expose the same native-download metadata without an entity body."""
    return await _download_manifest_member_response(
        request, manifest_id, public_id, transfer_id, item_id, head_only=True
    )


@protected_route(
    router.get,
    "/download-manifests/{manifest_id}/plan-entries/{entry_id}/content",
    [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def get_download_manifest_plan_entry(
    request: Request, manifest_id: str, entry_id: str
) -> StreamingResponse:
    """Deliver one authorized unchanged original or bounded raw transfer part."""
    entry = db_download_manifest_handler.get_transfer_manifest_plan_entry(
        manifest_id, request.user.id, entry_id
    )
    if entry is None:
        _not_found()
    manifest = entry.order.manifest
    assert_rom_visible(request, manifest.rom, not_found_detail=_NOT_FOUND)
    _valid_or_error(manifest)

    supplied_snapshot = request.headers.get("if-match") or request.query_params.get(
        "if_match"
    )
    if supplied_snapshot != entry.member.snapshot:
        _precondition_failed()
    bounds = _transfer_range_bounds(request.headers.get("range"), entry.byte_length)
    relative_start, relative_end = (
        bounds if bounds is not None else (0, max(entry.byte_length - 1, 0))
    )
    content_length = relative_end - relative_start + 1 if entry.byte_length else 0

    def mark_source_changed() -> None:
        db_download_manifest_handler.mark_manifest_source_changed(
            manifest.id, request.user.id
        )

    result = await db_download_manifest_handler.filesystem_handler_for_rom(
        manifest.rom
    ).open_verified_download_manifest_member(
        manifest.rom, entry.member, mark_source_changed
    )
    if result.state is not DownloadManifestTransferState.READY or result.lease is None:
        mark_source_changed()
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail={"code": "source_changed"},
        )
    lease = result.lease
    if (
        lease.size_bytes != entry.member.size_bytes
        or lease.snapshot != entry.member.snapshot
    ):
        lease.close()
        mark_source_changed()
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail={"code": "source_changed"},
        )

    filename = entry.destination
    if entry.kind is DownloadManifestPlanEntryKind.TRANSFER_PART:
        filename = f"{filename}.part-{entry.ordinal:05d}"
    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
        "Content-Disposition": manifest_attachment_disposition(filename),
        "ETag": entry.member.snapshot,
        "X-Download-Plan-Entry": entry.public_id,
    }
    response_status = status.HTTP_200_OK
    if bounds is not None:
        response_status = status.HTTP_206_PARTIAL_CONTENT
        headers["Content-Range"] = (
            f"bytes {relative_start}-{relative_end}/{entry.byte_length}"
        )
    return StreamingResponse(
        verified_manifest_chunks(
            lease,
            entry.byte_offset + relative_start,
            content_length,
            on_incomplete=mark_source_changed,
        ),
        status_code=response_status,
        media_type="application/octet-stream",
        headers=headers,
        background=BackgroundTask(lease.close),
    )
