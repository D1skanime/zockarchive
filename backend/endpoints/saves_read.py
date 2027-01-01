from fastapi import Body, HTTPException, Request, status
from fastapi.responses import FileResponse

from decorators.auth import protected_route
from endpoints.responses.assets import SaveSchema, SaveSummarySchema, SlotSummarySchema
from endpoints.save_router import router
from endpoints.saves import (
    _build_save_schema,
    _increment_session_counter,
    _resolve_device,
    _resolve_save_file,
    _resolve_save_platform,
    _syncs_for_save,
)
from handler.auth.constants import Scope
from handler.database import (
    db_device_handler,
    db_device_save_sync_handler,
    db_save_handler,
)
from handler.database.catalog_visibility import is_public_catalog_rom
from models.assets import Save


@protected_route(router.get, "", [Scope.ASSETS_READ])
def get_saves(
    request: Request,
    rom_id: int | None = None,
    platform_id: int | None = None,
    device_id: str | None = None,
    slot: str | None = None,
) -> list[SaveSchema]:
    """Retrieve saves for the current user."""
    device = _resolve_device(
        device_id, request.user.id, request.auth.scopes, Scope.DEVICES_READ
    )

    saves = db_save_handler.get_saves(
        user_id=request.user.id, rom_id=rom_id, platform_id=platform_id, slot=slot
    )
    saves = [
        save
        for save in saves
        if save.rom_id is None or is_public_catalog_rom(save.rom_id)
    ]

    if not device:
        return [_build_save_schema(save) for save in saves]

    syncs_by_save_id = db_device_save_sync_handler.get_syncs_for_saves(
        [s.id for s in saves]
    )

    return [
        _build_save_schema(save, syncs_by_save_id.get(save.id, []), device)
        for save in saves
    ]


@protected_route(router.get, "/identifiers", [Scope.ASSETS_READ])
def get_save_identifiers(request: Request) -> list[int]:
    """Retrieve save identifiers."""
    saves = db_save_handler.get_saves(
        user_id=request.user.id,
        only_fields=[Save.id, Save.rom_id],
    )

    return [
        save.id
        for save in saves
        if save.rom_id is None or is_public_catalog_rom(save.rom_id)
    ]


@protected_route(router.get, "/summary", [Scope.ASSETS_READ])
def get_saves_summary(request: Request, rom_id: int) -> SaveSummarySchema:
    """Retrieve saves summary grouped by slot."""
    if not is_public_catalog_rom(rom_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="ROM not found"
        )
    summary_data = db_save_handler.get_saves_summary(
        user_id=request.user.id, rom_id=rom_id
    )

    slots = [
        SlotSummarySchema(
            slot=slot_data["slot"],
            count=slot_data["count"],
            latest=_build_save_schema(slot_data["latest"]),
        )
        for slot_data in summary_data["slots"]
    ]

    return SaveSummarySchema(total_count=summary_data["total_count"], slots=slots)


@protected_route(router.get, "/{id}", [Scope.ASSETS_READ])
def get_save(request: Request, id: int, device_id: str | None = None) -> SaveSchema:
    """Retrieve a save by ID."""
    device = _resolve_device(
        device_id, request.user.id, request.auth.scopes, Scope.DEVICES_READ
    )

    save = db_save_handler.get_save(user_id=request.user.id, id=id)
    if not save:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Save with ID {id} not found",
        )

    _resolve_save_platform(
        request, save, not_found_detail=f"Save with ID {id} not found"
    )
    return _build_save_schema(save, _syncs_for_save(save.id, device), device)


@protected_route(router.get, "/{id}/content", [Scope.ASSETS_READ])
def download_save(
    request: Request,
    id: int,
    device_id: str | None = None,
    session_id: int | None = None,
    optimistic: bool = True,
) -> FileResponse:
    """Download a save file."""
    device = _resolve_device(
        device_id, request.user.id, request.auth.scopes, Scope.DEVICES_READ
    )

    # Owner can download any of their saves; everyone else only public ones.
    save = db_save_handler.get_save_by_id(id)
    if not save or (save.user_id != request.user.id and not save.is_public):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Save with ID {id} not found",
        )

    # Sharing must not override hidden live-ROM or retained-platform policy.
    _resolve_save_platform(
        request, save, not_found_detail=f"Save with ID {id} not found"
    )

    is_owner = save.user_id == request.user.id

    try:
        _, file_path = _resolve_save_file(save)
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Save file not found",
        ) from None

    # Sync bookkeeping only makes sense for the owner's own saves.
    if device and optimistic and is_owner:
        db_device_save_sync_handler.upsert_sync(
            device_id=device.id,
            save_id=save.id,
            synced_at=save.updated_at,
        )
        db_device_handler.update_last_seen(device_id=device.id, user_id=request.user.id)

    if session_id:
        _increment_session_counter(session_id, request.user.id)

    return FileResponse(path=str(file_path), filename=save.file_name)


@protected_route(router.post, "/{id}/downloaded", [Scope.DEVICES_WRITE])
def confirm_download(
    request: Request,
    id: int,
    device_id: str = Body(..., embed=True),
) -> SaveSchema:
    """Confirm a save was downloaded successfully."""
    save = db_save_handler.get_save(user_id=request.user.id, id=id)
    if not save:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Save with ID {id} not found",
        )

    device = _resolve_device(device_id, request.user.id)
    db_device_save_sync_handler.upsert_sync(
        device_id=device_id,
        save_id=save.id,
        synced_at=save.updated_at,
    )
    db_device_handler.update_last_seen(device_id=device_id, user_id=request.user.id)

    return _build_save_schema(save, _syncs_for_save(save.id, device), device)
