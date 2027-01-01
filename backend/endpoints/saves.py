from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path
from typing import Any

from fastapi import File, HTTPException, Request, UploadFile, status

from config import MAX_AUTOCLEANUP_LIMIT
from decorators.auth import protected_route
from endpoints.responses.assets import SaveSchema
from endpoints.roms import refresh_affected_smart_collections
from endpoints.save_helpers import DATETIME_TAG_PATTERN as DATETIME_TAG_PATTERN
from endpoints.save_helpers import _apply_datetime_tag as _apply_datetime_tag
from endpoints.save_helpers import _build_save_schema as _build_save_schema
from endpoints.save_helpers import (
    _increment_session_counter as _increment_session_counter,
)
from endpoints.save_helpers import _resolve_device as _resolve_device
from endpoints.save_helpers import _syncs_for_save as _syncs_for_save
from endpoints.save_router import router as router
from endpoints.storage_policy import (
    authorize_api_storage_operation,
    locked_owned_api_rom_upload,
)
from exceptions.endpoint_exceptions import RomNotFoundInDatabaseException
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_platform_visible, assert_rom_visible
from handler.database import (
    db_device_handler,
    db_device_save_sync_handler,
    db_platform_handler,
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
from handler.filesystem.owned_save_cleanup import (
    cleanup_owned_saves,
    snapshot_cleanup_target,
)
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation
from handler.scan_handler import scan_save, scan_screenshot
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from models.assets import Save
from models.platform import Platform
from utils.datetime import to_utc
from utils.filesystem import sanitize_filename
from utils.uploads import check_asset_upload_size


def _resolve_save_platform(
    request: Request, save: Save, *, not_found_detail: str
) -> Platform:
    """Resolve and authorize the platform that owns a live or retained save."""
    if save.rom is not None:
        assert_rom_visible(request, save.rom, not_found_detail=not_found_detail)
        return save.rom.platform

    retained_catalog = save.retained_catalog
    if retained_catalog is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Save has no live or retained catalog identity",
        )

    platform = db_platform_handler.get_platform(retained_catalog.platform_id)
    if platform is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=not_found_detail,
        )

    assert_platform_visible(request, platform, not_found_detail=not_found_detail)
    return platform


SAVE_FILE_UPLOAD = File(..., description="Save file to upload.")
SAVE_SCREENSHOT_UPLOAD = File(
    default=None,
    description="Screenshot file associated with this save.",
)


def _canonical_save_path(save: Save) -> str | None:
    if save.rom is None:
        return None
    return fs_resource_handler.get_pc_save_file_path(
        save.rom, save.file_name, save.emulator
    )


def _resolve_save_file(save: Save) -> tuple[Any, Path]:
    """Resolve canonical bytes first, then the row's known legacy path."""
    candidates: list[tuple[Any, str]] = []
    canonical_path = _canonical_save_path(save)
    if canonical_path is not None:
        candidates.append((fs_resource_handler, canonical_path))
    candidates.append((fs_asset_handler, save.full_path))

    for handler, relative_path in candidates:
        try:
            resolved = handler.validate_path(relative_path)
        except ValueError:
            continue
        if resolved.exists() and resolved.is_file():
            return handler, resolved
    raise FileNotFoundError(save.file_name)


def _save_reference_handler(save: Save) -> Any:
    canonical_path = _canonical_save_path(save)
    if (
        canonical_path is not None
        and save.file_path == canonical_path.rsplit("/", 1)[0]
    ):
        return fs_resource_handler
    return fs_asset_handler


def _save_cleanup_target(save: Save) -> tuple[Any, str]:
    """Use the same canonical-first, legacy-fallback location as save reads."""
    try:
        handler, path = _resolve_save_file(save)
        return handler.storage, path.relative_to(handler.base_path).as_posix()
    except FileNotFoundError:
        handler = _save_reference_handler(save)
        return handler.storage, f"{save.file_path}/{save.file_name}"


SAVE_FILE_UPDATE = File(default=None, description="Updated save file content.")
SAVE_SCREENSHOT_UPDATE = File(default=None, description="Updated screenshot file.")


@protected_route(router.post, "", [Scope.ASSETS_WRITE])
async def add_save(
    request: Request,
    rom_id: int,
    emulator: str | None = None,
    slot: str | None = None,
    device_id: str | None = None,
    session_id: int | None = None,
    overwrite: bool = False,
    autocleanup: bool = False,
    autocleanup_limit: int = 10,
    saveFile: UploadFile = SAVE_FILE_UPLOAD,
    screenshotFile: UploadFile | None = SAVE_SCREENSHOT_UPLOAD,
) -> SaveSchema:
    authorize_api_storage_operation(
        StorageOperation.WRITE, storage_composition.owned[OwnedStorageKind.ASSETS]
    )

    """Upload a save file for a ROM."""
    check_asset_upload_size(saveFile, "Save file")
    check_asset_upload_size(screenshotFile, "Screenshot file")

    # Keep at least the save just uploaded, and cap what a client can retain
    autocleanup_limit = max(1, min(autocleanup_limit, MAX_AUTOCLEANUP_LIMIT))

    device = _resolve_device(
        device_id, request.user.id, request.auth.scopes, Scope.DEVICES_WRITE
    )

    rom = db_rom_handler.get_rom(rom_id)
    if not rom:
        raise RomNotFoundInDatabaseException(rom_id)

    authorize_api_storage_operation(
        StorageOperation.WRITE, storage_composition.owned[OwnedStorageKind.RESOURCES]
    )

    if not saveFile.filename:
        log.error("Save file has no filename")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Save file has no filename"
        )

    try:
        sanitized_save_filename = sanitize_filename(saveFile.filename)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid save filename: {str(exc)}",
        ) from exc

    actual_filename = sanitized_save_filename
    if slot:
        actual_filename = _apply_datetime_tag(sanitized_save_filename)

    saves_path = fs_resource_handler.get_pc_save_path(rom, emulator)

    stale_evidence = None
    stale_owner_id = None
    async with locked_owned_api_rom_upload(
        rom, fs_resource_handler.storage, f"{saves_path}/{actual_filename}"
    ) as (session, rollback):
        require_private_asset_target(
            session,
            Save,
            rom,
            request.user.id,
            actual_filename,
            f"{saves_path}/{actual_filename}",
            fs_resource_handler.get_pc_save_file_path,
        )
        db_save = db_save_handler.get_save_by_filename(
            user_id=request.user.id,
            rom_id=rom.id,
            file_name=actual_filename,
            slot=slot,
            session=session,
        )
        colliding_save = db_save_handler.get_save_by_path(
            user_id=request.user.id,
            rom_id=rom.id,
            file_path=saves_path,
            file_name=actual_filename,
            session=session,
        )
        previous = {
            save.id: snapshot_cleanup_target(save, _save_cleanup_target)
            for save in (db_save, colliding_save)
            if save is not None
        }

        if device and slot and not overwrite:
            slot_saves = db_save_handler.get_saves(
                user_id=request.user.id,
                rom_id=rom.id,
                slot=slot,
                order_by="updated_at",
                session=session,
            )
            if slot_saves:
                latest_in_slot = slot_saves[0]
                sync = db_device_save_sync_handler.get_sync(
                    device_id=device.id, save_id=latest_in_slot.id, session=session
                )
                if not sync or to_utc(sync.last_synced_at) < to_utc(
                    latest_in_slot.updated_at
                ):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Slot has a newer save since your last sync",
                    )
        elif device and db_save and not overwrite:
            sync = db_device_save_sync_handler.get_sync(
                device_id=device.id, save_id=db_save.id, session=session
            )
            if sync and to_utc(sync.last_synced_at) < to_utc(db_save.updated_at):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Save has been updated since your last sync",
                )

        log.info(
            f"Uploading save {hl(actual_filename)} for {hl(str(rom.name), color=BLUE)}"
        )

        await fs_resource_handler.write_file(
            file=saveFile, path=saves_path, filename=actual_filename
        )
        rollback.published()

        scanned_save = await scan_save(
            file_name=actual_filename,
            user=request.user,
            platform_fs_slug=rom.platform.fs_slug,
            rom_id=rom_id,
            emulator=emulator,
            resource_path=saves_path,
        )

        if slot and scanned_save.content_hash and not overwrite:
            existing_by_hash = db_save_handler.get_save_by_content_hash(
                user_id=request.user.id,
                rom_id=rom.id,
                content_hash=scanned_save.content_hash,
                slot=slot,
                session=session,
            )
            if existing_by_hash:
                rollback.restore()
                rollback.published_attempted = False
                return _build_save_schema(
                    existing_by_hash,
                    _syncs_for_save(existing_by_hash.id, device),
                    device,
                )

        if db_save is None:
            # Refresh hash if the file already exists to avoid mismatched metadata.
            if (
                colliding_save
                and colliding_save.file_path == scanned_save.file_path
                and colliding_save.content_hash != scanned_save.content_hash
            ):
                db_save = colliding_save

        if db_save:
            # Track file path and emulator to prevent hash-content drift.
            stale_evidence = previous.get(db_save.id)
            stale_owner_id = db_save.id
            update_data: dict = {
                "file_size_bytes": scanned_save.file_size_bytes,
                "content_hash": scanned_save.content_hash,
                "file_path": scanned_save.file_path,
                "emulator": emulator,
            }
            if slot is not None:
                update_data["slot"] = slot
            db_save = db_save_handler.update_save(
                db_save.id, update_data, session=session
            )

        else:
            scanned_save.rom_id = rom.id
            scanned_save.user_id = request.user.id
            scanned_save.emulator = emulator
            scanned_save.slot = slot
            scanned_save.origin_device_id = device.id if device else None
            db_save = db_save_handler.add_save(save=scanned_save, session=session)

    if device:
        db_device_save_sync_handler.upsert_sync(
            device_id=device.id, save_id=db_save.id, synced_at=db_save.updated_at
        )
        db_device_handler.update_last_seen(device_id=device.id, user_id=request.user.id)

    if session_id:
        _increment_session_counter(session_id, request.user.id)

    if stale_evidence and stale_evidence[:2] == (
        fs_resource_handler.storage,
        f"{saves_path}/{actual_filename}",
    ):
        stale_evidence = None
    if stale_evidence or (slot and autocleanup):
        try:
            cleanup_owned_saves(
                rom.id,
                request.user.id,
                _save_cleanup_target,
                stale_evidence=stale_evidence,
                stale_owner_id=stale_owner_id,
                slot=slot if autocleanup else None,
                limit=autocleanup_limit if autocleanup else None,
            )
        except Exception as exc:
            log.error("Save uploaded, but cleanup failed", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Save was uploaded, but cleanup failed; reload before retrying",
            ) from exc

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
                db_screenshot_handler.add_screenshot(
                    screenshot=scanned_screenshot, session=session
                )

    rom_user = db_rom_handler.get_rom_user(rom_id=rom.id, user_id=request.user.id)
    if not rom_user:
        rom_user = db_rom_handler.add_rom_user(rom_id=rom.id, user_id=request.user.id)
    db_rom_handler.update_rom_user(
        rom_user.id, {"last_played": datetime.now(timezone.utc)}
    )

    refresh_affected_smart_collections([rom.id], membership_only=True)

    return _build_save_schema(db_save, _syncs_for_save(db_save.id, device), device)


# Register the original route groups in their established order.
_read = import_module("endpoints.saves_read")
_manage = import_module("endpoints.saves_manage")
get_saves = _read.get_saves
get_save_identifiers = _read.get_save_identifiers
get_saves_summary = _read.get_saves_summary
get_save = _read.get_save
download_save = _read.download_save
confirm_download = _read.confirm_download
update_save = _manage.update_save
update_save_visibility = _manage.update_save_visibility
delete_saves = _manage.delete_saves
track_save = _manage.track_save
untrack_save = _manage.untrack_save
