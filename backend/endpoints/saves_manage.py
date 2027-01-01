from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import Body, HTTPException, Request, UploadFile, status

import endpoints.saves as save_facade
from decorators.auth import protected_route
from endpoints.responses.assets import SaveSchema
from endpoints.roms import refresh_affected_smart_collections
from endpoints.save_router import router
from endpoints.saves import (
    SAVE_FILE_UPDATE,
    SAVE_SCREENSHOT_UPDATE,
    _build_save_schema,
    _resolve_device,
    _resolve_save_platform,
    _save_reference_handler,
    _syncs_for_save,
)
from endpoints.storage_policy import (
    locked_owned_api_asset_update,
)
from handler.auth.constants import Scope
from handler.database import (
    db_device_handler,
    db_device_save_sync_handler,
    db_rom_handler,
    db_save_handler,
    db_screenshot_handler,
)
from handler.database.owned_asset_write_scope import require_private_asset_target
from handler.filesystem import (
    fs_asset_handler,
    fs_resource_handler,
    storage_composition,
)
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation
from handler.scan_handler import scan_screenshot
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from models.assets import Save
from utils.filesystem import sanitize_filename
from utils.uploads import check_asset_upload_size


@protected_route(router.put, "/{id}", [Scope.ASSETS_WRITE])
async def update_save(
    request: Request,
    id: int,
    device_id: str | None = None,
    saveFile: UploadFile | None = SAVE_FILE_UPDATE,
    screenshotFile: UploadFile | None = SAVE_SCREENSHOT_UPDATE,
) -> SaveSchema:
    save_facade.authorize_api_storage_operation(
        StorageOperation.OVERWRITE, storage_composition.owned[OwnedStorageKind.ASSETS]
    )

    """Update a save file."""

    check_asset_upload_size(saveFile, "Save file")
    check_asset_upload_size(screenshotFile, "Screenshot file")

    device = _resolve_device(
        device_id, request.user.id, request.auth.scopes, Scope.DEVICES_WRITE
    )

    db_save = db_save_handler.get_save(user_id=request.user.id, id=id)
    if not db_save:
        error = f"Save with ID {id} not found"
        log.error(error)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error)

    platform = _resolve_save_platform(
        request, db_save, not_found_detail=f"Save with ID {id} not found"
    )
    if db_save.rom is None and screenshotFile is not None and screenshotFile.filename:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A detached save cannot update a ROM-owned screenshot",
        )

    if saveFile:
        update_handler: Any
        if db_save.rom is not None:
            save_facade.authorize_api_storage_operation(
                StorageOperation.OVERWRITE,
                storage_composition.owned[OwnedStorageKind.RESOURCES],
            )
            update_path = fs_resource_handler.get_pc_save_path(
                db_save.rom, db_save.emulator
            )
            update_handler = fs_resource_handler
            resource_path = update_path
        else:
            update_path = db_save.file_path
            update_handler = fs_asset_handler
            resource_path = None
        async with locked_owned_api_asset_update(
            Save,
            db_save,
            request.user.id,
            update_handler.storage,
            f"{update_path}/{db_save.file_name}",
        ) as (session, rollback):
            if db_save.rom is not None:
                require_private_asset_target(
                    session,
                    Save,
                    db_save.rom,
                    request.user.id,
                    db_save.file_name,
                    f"{update_path}/{db_save.file_name}",
                    fs_resource_handler.get_pc_save_file_path,
                )
            await update_handler.write_file(
                file=saveFile, path=update_path, filename=db_save.file_name
            )
            rollback.published()
            scanned_save = await save_facade.scan_save(
                file_name=db_save.file_name,
                user=request.user,
                platform_fs_slug=platform.fs_slug,
                rom_id=(
                    db_save.rom_id
                    if db_save.rom_id is not None
                    else db_save.retained_catalog.detached_rom_id
                ),
                emulator=db_save.emulator,
                resource_path=resource_path,
                storage_handler=update_handler,
            )
            db_save = db_save_handler.update_save(
                db_save.id,
                {
                    "file_size_bytes": scanned_save.file_size_bytes,
                    "content_hash": scanned_save.content_hash,
                    "file_path": update_path,
                },
                session=session,
            )

    if screenshotFile and screenshotFile.filename:
        try:
            sanitized_screenshot_filename = sanitize_filename(screenshotFile.filename)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid screenshot filename: {str(exc)}",
            ) from exc

        screenshots_path = fs_asset_handler.build_screenshots_file_path(
            user=request.user,
            platform_fs_slug=db_save.rom.platform_slug,
            rom_id=db_save.rom.id,
        )

        async with locked_owned_api_asset_update(
            Save,
            db_save,
            request.user.id,
            fs_asset_handler.storage,
            f"{screenshots_path}/{sanitized_screenshot_filename}",
        ) as (session, rollback):
            await fs_asset_handler.write_file(
                file=screenshotFile,
                path=screenshots_path,
                filename=sanitized_screenshot_filename,
            )
            rollback.published()

            # Scan or update screenshot
            scanned_screenshot = await scan_screenshot(
                file_name=sanitized_screenshot_filename,
                user=request.user,
                platform_fs_slug=db_save.rom.platform_slug,
                rom_id=db_save.rom.id,
            )
            db_screenshot = db_screenshot_handler.get_screenshot(
                file_name=sanitized_screenshot_filename,
                rom_id=db_save.rom.id,
                user_id=request.user.id,
                session=session,
            )
            if db_screenshot:
                db_screenshot = db_screenshot_handler.update_screenshot(
                    db_screenshot.id,
                    {"file_size_bytes": scanned_screenshot.file_size_bytes},
                    session=session,
                )
            else:
                scanned_screenshot.rom_id = db_save.rom.id
                scanned_screenshot.user_id = request.user.id
                db_screenshot_handler.add_screenshot(
                    screenshot=scanned_screenshot, session=session
                )

    # Detached saves have no live RomUser row to update.
    if db_save.rom_id is not None:
        rom_user = db_rom_handler.get_rom_user(db_save.rom_id, request.user.id)
        if not rom_user:
            rom_user = db_rom_handler.add_rom_user(db_save.rom_id, request.user.id)
        db_rom_handler.update_rom_user(
            rom_user.id, {"last_played": datetime.now(timezone.utc)}
        )

    if device:
        db_device_save_sync_handler.upsert_sync(
            device_id=device.id, save_id=db_save.id, synced_at=db_save.updated_at
        )
        db_device_handler.update_last_seen(device_id=device.id, user_id=request.user.id)

    return _build_save_schema(db_save, _syncs_for_save(db_save.id, device), device)


@protected_route(
    router.put,
    "/{id}/visibility",
    [Scope.ASSETS_WRITE],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
def update_save_visibility(
    request: Request,
    id: int,
    is_public: Annotated[bool, Body(embed=True)],
) -> SaveSchema:
    """Toggle a save's public/private visibility (owner only)."""
    save = db_save_handler.get_save_by_id(id)
    if not save or save.user_id != request.user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Save with ID {id} not found",
        )

    _resolve_save_platform(
        request, save, not_found_detail=f"Save with ID {id} not found"
    )
    updated = db_save_handler.update_save(id, {"is_public": is_public})

    # Keep the auto-captured thumbnail's visibility in sync so a shared save
    # still renders its preview for other users.
    if save.screenshot:
        db_screenshot_handler.update_screenshot(
            save.screenshot.id, {"is_public": is_public}
        )

    # Sharing a save exposes it to every other user's `has_saves` filter.
    if save.rom_id is not None:
        refresh_affected_smart_collections([save.rom_id], membership_only=True)

    return _build_save_schema(updated)


@protected_route(
    router.post,
    "/delete",
    [Scope.ASSETS_WRITE],
    responses={
        status.HTTP_400_BAD_REQUEST: {},
        status.HTTP_404_NOT_FOUND: {},
    },
)
async def delete_saves(
    request: Request,
    saves: Annotated[
        list[int],
        Body(
            description="List of save ids to delete from database.",
            embed=True,
        ),
    ],
) -> list[int]:
    save_facade.authorize_api_storage_operation(
        StorageOperation.DELETE, storage_composition.owned[OwnedStorageKind.ASSETS]
    )

    """Delete saves."""
    if not saves:
        error = "No saves were provided"
        log.error(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)

    affected_rom_ids: set[int] = set()

    for save_id in saves:
        save = db_save_handler.get_save(user_id=request.user.id, id=save_id)
        if not save:
            error = f"Save with ID {save_id} not found"
            log.error(error)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error)

        platform = _resolve_save_platform(
            request,
            save,
            not_found_detail=f"Save with ID {save_id} not found",
        )
        if save.rom_id is not None:
            affected_rom_ids.add(save.rom_id)
            save_facade.authorize_api_storage_operation(
                StorageOperation.DELETE,
                storage_composition.owned[OwnedStorageKind.RESOURCES],
            )
        db_save_handler.delete_save(save_id)

        log.info(
            f"Deleting save {hl(save.file_name)} [{platform.fs_slug}] from filesystem"
        )
        try:
            file_path = save.full_path
            await _save_reference_handler(save).remove_file(file_path=file_path)
        except FileNotFoundError:
            error = f"Save file {hl(save.file_name)} not found for platform {hl(platform.name, color=BLUE)}[{hl(platform.fs_slug)}]"
            log.error(error)

        if save.screenshot:
            db_screenshot_handler.delete_screenshot(save.screenshot.id)

            try:
                file_path = f"{save.screenshot.file_path}/{save.screenshot.file_name}"
                await fs_asset_handler.remove_file(file_path=file_path)
            except FileNotFoundError:
                error = f"Screenshot file {hl(save.screenshot.file_name)} not found for save {hl(save.file_name)}[{hl(platform.fs_slug)}]"
                log.error(error)

    if affected_rom_ids:
        refresh_affected_smart_collections(list(affected_rom_ids), membership_only=True)

    return saves


@protected_route(router.post, "/{id}/track", [Scope.DEVICES_WRITE])
def track_save(
    request: Request,
    id: int,
    device_id: str = Body(..., embed=True),
) -> SaveSchema:
    """Re-enable sync tracking for a save on a device."""
    save = db_save_handler.get_save(user_id=request.user.id, id=id)
    if not save:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Save with ID {id} not found",
        )

    device = _resolve_device(device_id, request.user.id)
    db_device_save_sync_handler.set_untracked(
        device_id=device_id, save_id=id, untracked=False
    )

    return _build_save_schema(save, _syncs_for_save(save.id, device), device)


@protected_route(router.post, "/{id}/untrack", [Scope.DEVICES_WRITE])
def untrack_save(
    request: Request,
    id: int,
    device_id: str = Body(..., embed=True),
) -> SaveSchema:
    """Disable sync tracking for a save on a device."""
    save = db_save_handler.get_save(user_id=request.user.id, id=id)
    if not save:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Save with ID {id} not found",
        )

    device = _resolve_device(device_id, request.user.id)
    db_device_save_sync_handler.set_untracked(
        device_id=device_id, save_id=id, untracked=True
    )

    return _build_save_schema(save, _syncs_for_save(save.id, device), device)
