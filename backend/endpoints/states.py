from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path
from typing import Any

from fastapi import File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse

from decorators.auth import protected_route
from endpoints.responses.assets import StateSchema
from endpoints.roms import refresh_affected_smart_collections
from endpoints.state_router import router as router
from endpoints.storage_policy import (
    authorize_api_storage_operation,
    locked_owned_api_rom_upload,
)
from exceptions.endpoint_exceptions import RomNotFoundInDatabaseException
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_platform_visible, assert_rom_visible
from handler.database import (
    db_platform_handler,
    db_rom_handler,
    db_screenshot_handler,
    db_state_handler,
)
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.database.catalog_visibility import is_public_catalog_rom
from handler.database.owned_asset_write_scope import require_private_asset_target
from handler.filesystem import (
    fs_asset_handler,
    fs_resource_handler,
    storage_composition,
)
from handler.filesystem.assets_handler import build_asset_file_response
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation
from handler.scan_handler import scan_screenshot, scan_state
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from models.assets import State
from models.platform import Platform
from utils.filesystem import sanitize_filename
from utils.uploads import check_asset_upload_size


def _resolve_state_platform(
    request: Request, state: State, *, not_found_detail: str
) -> Platform:
    """Resolve and authorize the platform that owns a live or retained state."""
    if state.rom is not None:
        assert_rom_visible(request, state.rom, not_found_detail=not_found_detail)
        return state.rom.platform

    retained_catalog = state.retained_catalog
    if retained_catalog is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="State has no live or retained catalog identity",
        )

    platform = db_platform_handler.get_platform(retained_catalog.platform_id)
    if platform is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=not_found_detail,
        )

    assert_platform_visible(request, platform, not_found_detail=not_found_detail)
    return platform


def _canonical_state_path(state: State) -> str | None:
    if state.rom is None:
        return None
    return fs_resource_handler.get_pc_state_file_path(
        state.rom, state.file_name, state.emulator
    )


def _resolve_state_file(state: State) -> tuple[Any, Path]:
    """Resolve canonical bytes first, then the row's known legacy path."""
    candidates: list[tuple[Any, str]] = []
    canonical_path = _canonical_state_path(state)
    if canonical_path is not None:
        candidates.append((fs_resource_handler, canonical_path))
    candidates.append((fs_asset_handler, state.full_path))

    for handler, relative_path in candidates:
        try:
            resolved = handler.validate_path(relative_path)
        except ValueError:
            continue
        if resolved.exists() and resolved.is_file():
            return handler, resolved
    raise FileNotFoundError(state.file_name)


def _state_reference_handler(state: State) -> Any:
    canonical_path = _canonical_state_path(state)
    if (
        canonical_path is not None
        and state.file_path == canonical_path.rsplit("/", 1)[0]
    ):
        return fs_resource_handler
    return fs_asset_handler


STATE_FILE_UPLOAD = File(..., description="State file to upload.")
STATE_SCREENSHOT_UPLOAD = File(
    default=None,
    description="Screenshot file associated with this state.",
)
STATE_FILE_UPDATE = File(default=None, description="Updated state file content.")
STATE_SCREENSHOT_UPDATE = File(default=None, description="Updated screenshot file.")


@protected_route(router.post, "", [Scope.ASSETS_WRITE])
async def add_state(
    request: Request,
    rom_id: int,
    emulator: str | None = None,
    stateFile: UploadFile = STATE_FILE_UPLOAD,
    screenshotFile: UploadFile | None = STATE_SCREENSHOT_UPLOAD,
) -> StateSchema:
    authorize_api_storage_operation(
        StorageOperation.WRITE, storage_composition.owned[OwnedStorageKind.ASSETS]
    )

    check_asset_upload_size(stateFile, "State file")
    check_asset_upload_size(screenshotFile, "Screenshot file")

    rom = db_rom_handler.get_rom(rom_id)
    if not rom:
        raise RomNotFoundInDatabaseException(rom_id)

    authorize_api_storage_operation(
        StorageOperation.WRITE, storage_composition.owned[OwnedStorageKind.RESOURCES]
    )

    log.info(f"Uploading state of {rom.name}")

    states_path = fs_resource_handler.get_pc_state_path(rom, emulator)

    if not stateFile.filename:
        log.error("State file has no filename")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="State file has no filename"
        )

    try:
        sanitized_state_filename = sanitize_filename(stateFile.filename)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid state filename: {str(exc)}",
        ) from exc

    rom = db_rom_handler.get_rom(rom_id)
    if not rom:
        raise RomNotFoundInDatabaseException(rom_id)

    log.info(
        f"Uploading state {hl(sanitized_state_filename)} for {hl(str(rom.name), color=BLUE)}"
    )

    states_path = fs_resource_handler.get_pc_state_path(rom, emulator)

    async with locked_owned_api_rom_upload(
        rom, fs_resource_handler.storage, f"{states_path}/{sanitized_state_filename}"
    ) as (session, rollback):
        require_private_asset_target(
            session,
            State,
            rom,
            request.user.id,
            sanitized_state_filename,
            f"{states_path}/{sanitized_state_filename}",
            fs_resource_handler.get_pc_state_file_path,
        )
        db_state = db_state_handler.get_state_by_filename(
            user_id=request.user.id,
            rom_id=rom.id,
            file_name=sanitized_state_filename,
            session=session,
        )
        if (
            db_state
            and fs_resource_handler.get_pc_state_path(rom, db_state.emulator)
            != states_path
        ):
            raise CatalogFenceUnavailable(
                "State filename belongs to a different emulator"
            )
        await fs_resource_handler.write_file(
            file=stateFile, path=states_path, filename=sanitized_state_filename
        )
        rollback.published()

        # Scan or update state
        scanned_state = await scan_state(
            file_name=sanitized_state_filename,
            user=request.user,
            platform_fs_slug=rom.platform.fs_slug,
            rom_id=rom_id,
            emulator=emulator,
            resource_path=states_path,
        )
        if db_state:
            db_state = db_state_handler.update_state(
                db_state.id,
                {"file_size_bytes": scanned_state.file_size_bytes},
                session=session,
            )
        else:
            scanned_state.rom_id = rom.id
            scanned_state.user_id = request.user.id
            scanned_state.emulator = emulator
            db_state = db_state_handler.add_state(state=scanned_state, session=session)

    if screenshotFile and screenshotFile.filename:
        try:
            sanitized_screenshot_filename = sanitize_filename(screenshotFile.filename)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid screenshot filename: {str(exc)}",
            ) from exc

        screenshots_path = fs_asset_handler.build_screenshots_file_path(
            user=request.user, platform_fs_slug=rom.platform_slug, rom_id=rom.id
        )

        async with locked_owned_api_rom_upload(
            rom,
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
                platform_fs_slug=rom.platform_slug,
                rom_id=rom.id,
            )
            db_screenshot = db_screenshot_handler.get_screenshot(
                file_name=sanitized_screenshot_filename,
                rom_id=rom.id,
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
                scanned_screenshot.rom_id = rom.id
                scanned_screenshot.user_id = request.user.id
                db_screenshot = db_screenshot_handler.add_screenshot(
                    screenshot=scanned_screenshot, session=session
                )

    # Set the last played time for the current user
    rom_user = db_rom_handler.get_rom_user(rom_id=rom.id, user_id=request.user.id)
    if not rom_user:
        rom_user = db_rom_handler.add_rom_user(rom_id=rom.id, user_id=request.user.id)
    db_rom_handler.update_rom_user(
        rom_user.id, {"last_played": datetime.now(timezone.utc)}
    )

    # Refetch the rom to get updated states
    rom = db_rom_handler.get_rom(rom_id)
    if not rom:
        raise RomNotFoundInDatabaseException(rom_id)

    refresh_affected_smart_collections([rom.id], membership_only=True)

    return StateSchema.model_validate(db_state)


@protected_route(router.get, "", [Scope.ASSETS_READ])
def get_states(
    request: Request, rom_id: int | None = None, platform_id: int | None = None
) -> list[StateSchema]:
    states = db_state_handler.get_states(
        user_id=request.user.id, rom_id=rom_id, platform_id=platform_id
    )

    return [
        StateSchema.model_validate(state)
        for state in states
        if state.rom_id is None or is_public_catalog_rom(state.rom_id)
    ]


@protected_route(router.get, "/identifiers", [Scope.ASSETS_READ])
def get_state_identifiers(
    request: Request,
) -> list[int]:
    """Get state identifiers endpoint

    Args:
        request (Request): Fastapi Request object

    Returns:
        list[int]: List of state IDs
    """
    states = db_state_handler.get_states(
        user_id=request.user.id,
        only_fields=[State.id, State.rom_id],
    )

    return [
        state.id
        for state in states
        if state.rom_id is None or is_public_catalog_rom(state.rom_id)
    ]


@protected_route(router.get, "/{id}", [Scope.ASSETS_READ])
def get_state(request: Request, id: int) -> StateSchema:
    state = db_state_handler.get_state(user_id=request.user.id, id=id)

    if not state:
        error = f"State with ID {id} not found"
        log.error(error)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error)

    _resolve_state_platform(
        request, state, not_found_detail=f"State with ID {id} not found"
    )
    return StateSchema.model_validate(state)


@protected_route(router.get, "/{id}/content", [Scope.ASSETS_READ])
def download_state(request: Request, id: int) -> FileResponse:
    """Download a state file. Owner can download any of their states; everyone
    else only public ones."""
    state = db_state_handler.get_state_by_id(id)
    if not state or (state.user_id != request.user.id and not state.is_public):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"State with ID {id} not found",
        )

    # Sharing must not override hidden live-ROM or retained-platform policy.
    _resolve_state_platform(
        request, state, not_found_detail=f"State with ID {id} not found"
    )

    try:
        _, file_path = _resolve_state_file(state)
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="State file not found",
        ) from None

    return build_asset_file_response(file_path, filename=state.file_name)


_manage = import_module("endpoints.states_manage")
update_state = _manage.update_state
update_state_visibility = _manage.update_state_visibility
delete_states = _manage.delete_states
