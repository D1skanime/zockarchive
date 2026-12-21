"""Protected parent-ROM media routes backed exclusively by owned resources."""

import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import PurePosixPath
from typing import Annotated, cast

from fastapi import File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import StreamingResponse

from decorators.auth import protected_route
from endpoints.responses.rom import (
    DetailedRomSchema,
    OwnedCoverSelectionRequest,
    OwnedHeroFocusRequest,
    ProviderMediaRefreshResponse,
    RomLocalBackgroundAudioRequest,
    RomOwnedBackgroundAudioRequest,
    RomOwnedMediaPlacementMutationRequest,
    RomOwnedMediaReorderRequest,
    RomOwnedMediaSchema,
)
from endpoints.responses.rom_detail import (
    OwnedHeroSelectionRequest,
    OwnedLogoSelectionRequest,
)
from endpoints.responses.rom_media import ProviderMediaRefreshOutcome
from exceptions.endpoint_exceptions import RomNotFoundInDatabaseException
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_rom_visible
from handler.database import db_rom_handler
from handler.filesystem import fs_resource_handler, storage_composition
from handler.filesystem.storage_access import OwnedRead, open_owned_access
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation
from handler.metadata.rom_media import (
    ProviderMediaOperationError,
    prepare_provider_media_refresh,
    refresh_provider_media_inventories,
)
from models.rom import RomOwnedMediaRole
from utils.router import APIRouter

router = APIRouter()
_AUDIO_LIMIT = 512 * 1024 * 1024
_IMAGE_LIMIT = 10 * 1024 * 1024
_MEDIA_STREAM_CHUNK_SIZE = 256 * 1024
PROVIDER_MEDIA_CONFLICT_RESPONSE: dict[int, dict[str, object]] = {
    status.HTTP_409_CONFLICT: {}
}


def _visible_rom(request: Request, rom_id: int):
    rom = db_rom_handler.get_rom(rom_id)
    if rom is None:
        raise RomNotFoundInDatabaseException(rom_id)
    assert_rom_visible(request, rom)
    return rom


def _owned_media_chunks(access: OwnedRead, size: int) -> Iterator[bytes]:
    """Read an already-authorized owned resource in bounded worker-thread chunks."""
    remaining = size
    try:
        os.lseek(access.fileno(), 0, os.SEEK_SET)
        while remaining:
            chunk = os.read(access.fileno(), min(_MEDIA_STREAM_CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk
    finally:
        access.close()


def _conflict(value):
    if value is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Media catalog changed"
        )
    return value


def _detailed_rom_response(rom_id: int, request: Request) -> DetailedRomSchema:
    """Serialize a fully hydrated ROM after a media mutation commits."""
    rom = db_rom_handler.get_rom(rom_id)
    if rom is None:
        raise RomNotFoundInDatabaseException(rom_id)
    return DetailedRomSchema.from_orm_with_request(rom, request)


def provider_media_conflict(stage: str, candidate: str | None = None) -> HTTPException:
    """Translate provider-media operation failures at the HTTP boundary."""
    detail = f"Provider media {stage} failed"
    if candidate:
        detail = f"{detail}: {candidate}"
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


@protected_route(router.get, "/{id}/media", [Scope.ROMS_READ])
async def get_media(request: Request, id: int) -> list[RomOwnedMediaSchema]:
    _visible_rom(request, id)
    return [
        RomOwnedMediaSchema.model_validate(item)
        for item in db_rom_handler.get_owned_media_catalog(id)
    ]


@protected_route(router.post, "/{id}/media/refresh", [Scope.ROMS_WRITE])
async def refresh_media(
    request: Request, id: int, expected_version: datetime
) -> ProviderMediaRefreshResponse:
    """Explicitly reconcile provider images without changing user placements."""
    rom = _visible_rom(request, id)
    try:
        rom, inventories = await prepare_provider_media_refresh(rom, expected_version)
        _, failures, outcomes = await refresh_provider_media_inventories(
            rom, rom.updated_at, inventories
        )
    except ProviderMediaOperationError as exc:
        raise provider_media_conflict(exc.stage) from None
    except ValueError as exc:
        raise provider_media_conflict("normalization") from exc
    return ProviderMediaRefreshResponse(
        rom=_detailed_rom_response(id, request),
        provider_media_outcomes=[
            ProviderMediaRefreshOutcome(
                role=outcome.role,
                provider=outcome.provider,
                outcome=outcome.outcome,
                count=outcome.count,
            )
            for outcome in outcomes
        ],
    )


@protected_route(router.get, "/{id}/media/{media_id}/content", [Scope.ROMS_READ])
async def get_media_content(request: Request, id: int, media_id: int):
    _visible_rom(request, id)
    media = next(
        (
            item
            for item in db_rom_handler.get_owned_media_catalog(id)
            if item.id == media_id and item.owned_path
        ),
        None,
    )
    if media is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    access = cast(
        OwnedRead,
        open_owned_access(
            storage_composition.owned[OwnedStorageKind.RESOURCES],
            StorageOperation.READ,
            media.owned_path,
        ),
    )
    try:
        size = os.fstat(access.fileno()).st_size
    except OSError:
        access.close()
        raise
    return StreamingResponse(
        _owned_media_chunks(access, size),
        media_type=media.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{PurePosixPath(media.owned_path).name}"',
            "Content-Length": str(size),
            "X-Content-Type-Options": "nosniff",
        },
    )


@protected_route(router.post, "/{id}/media/placements", [Scope.ROMS_WRITE])
async def set_placement(
    request: Request, id: int, payload: RomOwnedMediaPlacementMutationRequest
) -> DetailedRomSchema:
    _visible_rom(request, id)
    _conflict(
        db_rom_handler.set_owned_media_placement(
            id, payload.media_id, payload.expected_version, payload.surface, True
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.delete, "/{id}/media/placements/{media_id}", [Scope.ROMS_WRITE])
async def remove_placement(
    request: Request, id: int, media_id: int, surface: str, expected_version: datetime
) -> DetailedRomSchema:
    _visible_rom(request, id)
    from models.rom import RomOwnedMediaSurface

    _conflict(
        db_rom_handler.set_owned_media_placement(
            id, media_id, expected_version, RomOwnedMediaSurface(surface), False
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.put, "/{id}/media/placements", [Scope.ROMS_WRITE])
async def reorder_placements(
    request: Request, id: int, payload: RomOwnedMediaReorderRequest
) -> DetailedRomSchema:
    _visible_rom(request, id)
    _conflict(
        db_rom_handler.replace_owned_media_placements(
            id, payload.expected_version, payload.surface, payload.media_ids
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.put, "/{id}/media/local-background-audio", [Scope.ROMS_WRITE])
async def replace_local_background_audio(
    request: Request, id: int, payload: RomLocalBackgroundAudioRequest
) -> DetailedRomSchema:
    _visible_rom(request, id)
    _conflict(
        db_rom_handler.replace_local_background_audio(
            id, payload.expected_version, payload.file_ids
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.put, "/{id}/media/owned-background-audio", [Scope.ROMS_WRITE])
async def replace_owned_background_audio(
    request: Request, id: int, payload: RomOwnedBackgroundAudioRequest
) -> DetailedRomSchema:
    _visible_rom(request, id)
    _conflict(
        db_rom_handler.replace_owned_background_audio(
            id, payload.expected_version, payload.media_ids
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.post, "/{id}/media/upload", [Scope.ROMS_WRITE])
async def upload_media(
    request: Request,
    id: int,
    expected_version: Annotated[datetime, Form()],
    role: Annotated[RomOwnedMediaRole, Form()],
    media: Annotated[UploadFile, File()],
) -> DetailedRomSchema:
    rom = _visible_rom(request, id)
    label = media.filename or "upload"
    content = await media.read(
        (_AUDIO_LIMIT if role is RomOwnedMediaRole.SOUNDTRACK else _IMAGE_LIMIT) + 1
    )
    path: str | None = None
    try:
        if role is RomOwnedMediaRole.SOUNDTRACK:
            extension = PurePosixPath(label).suffix
            path, mime_type = await fs_resource_handler.store_owned_media_audio(
                rom, content, extension
            )
        elif role in {
            RomOwnedMediaRole.ARTWORK,
            RomOwnedMediaRole.COVER,
            RomOwnedMediaRole.HERO,
            RomOwnedMediaRole.LOGO,
        }:
            if len(content) > _IMAGE_LIMIT:
                raise ValueError("Owned media image exceeds the 10 MiB limit")
            path, mime_type = await fs_resource_handler.store_owned_media_image(
                rom, role, content
            )
        else:
            raise ValueError(
                "Only cover, artwork, hero, logo and soundtrack uploads are accepted"
            )
        applied = db_rom_handler.create_owned_upload_media(
            id, expected_version, role, label, mime_type, path
        )
        if applied is None:
            raise ValueError("Media catalog changed")
    except ValueError as exc:
        if path is not None:
            await fs_resource_handler.remove_file(path)
        detail = str(exc)
        if "exceeds the 10 MiB limit" in detail:
            code = "media_too_large"
            response_status = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
        elif detail == "Media catalog changed":
            code = "media_catalog_conflict"
            response_status = status.HTTP_409_CONFLICT
        else:
            code = "invalid_visual_media"
            response_status = status.HTTP_422_UNPROCESSABLE_ENTITY
        raise HTTPException(
            status_code=response_status,
            detail={
                "code": code,
                "message": detail,
                **({"limit_bytes": _IMAGE_LIMIT} if code == "media_too_large" else {}),
            },
        ) from exc
    return _detailed_rom_response(id, request)


@protected_route(router.put, "/{id}/media/logo", [Scope.ROMS_WRITE])
async def select_logo_media(
    request: Request, id: int, payload: OwnedLogoSelectionRequest
) -> DetailedRomSchema:
    """Select or clear the one optional logo without changing gallery placements."""
    _visible_rom(request, id)
    _conflict(
        db_rom_handler.set_active_owned_logo_media(
            id, payload.media_id, payload.expected_version
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.put, "/{id}/media/hero", [Scope.ROMS_WRITE])
async def select_hero_media(
    request: Request, id: int, payload: OwnedHeroSelectionRequest
) -> DetailedRomSchema:
    """Select or clear the Hero independently of background placements."""
    _visible_rom(request, id)
    _conflict(
        db_rom_handler.set_active_owned_hero_media(
            id, payload.media_id, payload.expected_version
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.put, "/{id}/media/hero/focus", [Scope.ROMS_WRITE])
async def set_hero_focus(
    request: Request, id: int, payload: OwnedHeroFocusRequest
) -> DetailedRomSchema:
    """Persist or clear the focal point for one active owned Hero candidate."""
    _visible_rom(request, id)
    _conflict(
        db_rom_handler.set_owned_hero_focus(
            id,
            payload.media_id,
            payload.focus_x,
            payload.focus_y,
            payload.expected_version,
        )
    )
    return _detailed_rom_response(id, request)


@protected_route(router.post, "/{id}/media/cover", [Scope.ROMS_WRITE])
async def select_cover_media(
    request: Request, id: int, payload: OwnedCoverSelectionRequest
) -> DetailedRomSchema:
    """Select a retained cover without modifying its validated source bytes."""
    _visible_rom(request, id)
    if payload.media_id == 0:
        if (
            db_rom_handler.select_owned_cover_media(
                id, 0, payload.expected_version, "", ""
            )
            is None
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        return _detailed_rom_response(id, request)
    candidate = next(
        (
            item
            for item in db_rom_handler.get_owned_media_catalog(id)
            if item.id == payload.media_id
            and item.role is RomOwnedMediaRole.COVER
            and item.owned_path
        ),
        None,
    )
    if candidate is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    if not await fs_resource_handler.file_exists(candidate.owned_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    # Validated originals are immutable; selection changes references only.
    applied = db_rom_handler.select_owned_cover_media(
        id,
        payload.media_id,
        payload.expected_version,
        candidate.owned_path,
        candidate.owned_path,
    )
    if applied is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)

    return _detailed_rom_response(id, request)


@protected_route(router.delete, "/{id}/media/cover/original", [Scope.ROMS_WRITE])
async def delete_original_cover(
    request: Request, id: int, expected_version: datetime
) -> DetailedRomSchema:
    """Remove the retained source, preserving independent selected candidates."""
    _visible_rom(request, id)
    _conflict(db_rom_handler.delete_original_cover(id, expected_version))
    return _detailed_rom_response(id, request)


@protected_route(router.delete, "/{id}/media/{media_id}", [Scope.ROMS_WRITE])
async def delete_media(
    request: Request, id: int, media_id: int, expected_version: datetime
) -> DetailedRomSchema:
    _visible_rom(request, id)
    applied = _conflict(
        db_rom_handler.delete_owned_media(id, media_id, expected_version)
    )
    for path in applied.owned_paths:
        try:
            await fs_resource_handler.remove_file(path)
        except OSError:
            db_rom_handler.create_owned_media_cleanup_intent(id, media_id, path)
    return _detailed_rom_response(id, request)
