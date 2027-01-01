from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import Body, HTTPException, Request, UploadFile, status

import endpoints.states as state_facade
from decorators.auth import protected_route
from endpoints.responses.assets import StateSchema
from endpoints.roms import refresh_affected_smart_collections
from endpoints.state_router import router
from endpoints.states import (
    STATE_FILE_UPDATE,
    STATE_SCREENSHOT_UPDATE,
    _resolve_state_platform,
    _state_reference_handler,
)
from endpoints.storage_policy import (
    locked_owned_api_asset_update,
)
from handler.auth.constants import Scope
from handler.database import (
    db_rom_handler,
    db_screenshot_handler,
    db_state_handler,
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
from models.assets import State
from utils.filesystem import sanitize_filename
from utils.uploads import check_asset_upload_size


@protected_route(router.put, "/{id}", [Scope.ASSETS_WRITE])
async def update_state(
    request: Request,
    id: int,
    stateFile: UploadFile | None = STATE_FILE_UPDATE,
    screenshotFile: UploadFile | None = STATE_SCREENSHOT_UPDATE,
) -> StateSchema:
    state_facade.authorize_api_storage_operation(
        StorageOperation.OVERWRITE, storage_composition.owned[OwnedStorageKind.ASSETS]
    )

    check_asset_upload_size(stateFile, "State file")
    check_asset_upload_size(screenshotFile, "Screenshot file")

    db_state = db_state_handler.get_state(user_id=request.user.id, id=id)
    if not db_state:
        error = f"State with ID {id} not found"
        log.error(error)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error)

    _resolve_state_platform(
        request, db_state, not_found_detail=f"State with ID {id} not found"
    )
    if db_state.rom is None and screenshotFile is not None and screenshotFile.filename:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A detached state cannot update a ROM-owned screenshot",
        )

    if stateFile:
        update_handler: Any
        if db_state.rom is not None:
            state_facade.authorize_api_storage_operation(
                StorageOperation.OVERWRITE,
                storage_composition.owned[OwnedStorageKind.RESOURCES],
            )
            update_path = fs_resource_handler.get_pc_state_path(
                db_state.rom, db_state.emulator
            )
            update_handler = fs_resource_handler
        else:
            update_path = db_state.file_path
            update_handler = fs_asset_handler
        async with locked_owned_api_asset_update(
            State,
            db_state,
            request.user.id,
            update_handler.storage,
            f"{update_path}/{db_state.file_name}",
        ) as (session, rollback):
            if db_state.rom is not None:
                require_private_asset_target(
                    session,
                    State,
                    db_state.rom,
                    request.user.id,
                    db_state.file_name,
                    f"{update_path}/{db_state.file_name}",
                    fs_resource_handler.get_pc_state_file_path,
                )
            await update_handler.write_file(
                file=stateFile, path=update_path, filename=db_state.file_name
            )
            rollback.published()
            db_state = db_state_handler.update_state(
                db_state.id,
                {"file_size_bytes": stateFile.size, "file_path": update_path},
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
            platform_fs_slug=db_state.rom.platform_slug,
            rom_id=db_state.rom.id,
        )

        async with locked_owned_api_asset_update(
            State,
            db_state,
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
                platform_fs_slug=db_state.rom.platform_slug,
                rom_id=db_state.rom.id,
            )
            db_screenshot = db_screenshot_handler.get_screenshot(
                file_name=sanitized_screenshot_filename,
                rom_id=db_state.rom.id,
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
                scanned_screenshot.rom_id = db_state.rom.id
                scanned_screenshot.user_id = request.user.id
                db_screenshot = db_screenshot_handler.add_screenshot(
                    screenshot=scanned_screenshot, session=session
                )

    # Detached states have no live RomUser row to update.
    if db_state.rom_id is not None:
        rom_user = db_rom_handler.get_rom_user(db_state.rom_id, request.user.id)
        if not rom_user:
            rom_user = db_rom_handler.add_rom_user(db_state.rom_id, request.user.id)
        db_rom_handler.update_rom_user(
            rom_user.id, {"last_played": datetime.now(timezone.utc)}
        )

    # Refetch the state to get updated fields
    return StateSchema.model_validate(db_state)


@protected_route(
    router.put,
    "/{id}/visibility",
    [Scope.ASSETS_WRITE],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
def update_state_visibility(
    request: Request,
    id: int,
    is_public: Annotated[bool, Body(embed=True)],
) -> StateSchema:
    """Toggle a state's public/private visibility (owner only)."""
    state = db_state_handler.get_state_by_id(id)
    if not state or state.user_id != request.user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"State with ID {id} not found",
        )

    _resolve_state_platform(
        request, state, not_found_detail=f"State with ID {id} not found"
    )
    updated = db_state_handler.update_state(id, {"is_public": is_public})

    # Keep the auto-captured thumbnail's visibility in sync so a shared state
    # still renders its preview for other users.
    if state.screenshot:
        db_screenshot_handler.update_screenshot(
            state.screenshot.id, {"is_public": is_public}
        )

    # Sharing a state exposes it to every other user's `has_states` filter.
    if state.rom_id is not None:
        refresh_affected_smart_collections([state.rom_id], membership_only=True)

    return StateSchema.model_validate(updated)


@protected_route(
    router.post,
    "/delete",
    [Scope.ASSETS_WRITE],
    responses={
        status.HTTP_400_BAD_REQUEST: {},
        status.HTTP_404_NOT_FOUND: {},
    },
)
async def delete_states(
    request: Request,
    states: Annotated[
        list[int],
        Body(
            description="List of states ids to delete from database.",
            embed=True,
        ),
    ],
) -> list[int]:
    state_facade.authorize_api_storage_operation(
        StorageOperation.DELETE, storage_composition.owned[OwnedStorageKind.ASSETS]
    )

    """Delete states."""
    if not states:
        error = "No states were provided"
        log.error(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)

    affected_rom_ids: set[int] = set()

    for state_id in states:
        state = db_state_handler.get_state(user_id=request.user.id, id=state_id)
        if not state:
            error = f"State with ID {state_id} not found"
            log.error(error)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error)

        platform = _resolve_state_platform(
            request,
            state,
            not_found_detail=f"State with ID {state_id} not found",
        )
        if state.rom_id is not None:
            affected_rom_ids.add(state.rom_id)
            state_facade.authorize_api_storage_operation(
                StorageOperation.DELETE,
                storage_composition.owned[OwnedStorageKind.RESOURCES],
            )
        db_state_handler.delete_state(state_id)
        log.info(
            f"Deleting state {hl(state.file_name)} [{platform.fs_slug}] from filesystem"
        )

        try:
            file_path = f"{state.file_path}/{state.file_name}"
            await _state_reference_handler(state).remove_file(file_path=file_path)
        except FileNotFoundError:
            error = f"State file {hl(state.file_name)} not found for platform {hl(platform.name, color=BLUE)}[{hl(platform.fs_slug)}]"
            log.error(error)

        if state.screenshot:
            db_screenshot_handler.delete_screenshot(state.screenshot.id)

            try:
                file_path = f"{state.screenshot.file_path}/{state.screenshot.file_name}"
                await fs_asset_handler.remove_file(file_path=file_path)
            except FileNotFoundError:
                error = f"Screenshot file {hl(state.screenshot.file_name)} not found for state {hl(state.file_name)}[{hl(platform.fs_slug)}]"
                log.error(error)

    if affected_rom_ids:
        refresh_affected_smart_collections(list(affected_rom_ids), membership_only=True)

    return states
