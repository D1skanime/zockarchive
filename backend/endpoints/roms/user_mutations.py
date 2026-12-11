# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from .base import *
from .shared import *


@protected_route(
    router.post,
    "/{id}/convert-to-folder",
    [Scope.ROMS_WRITE],
    responses={
        status.HTTP_404_NOT_FOUND: {},
        status.HTTP_409_CONFLICT: {},
    },
)
async def convert_rom_to_folder(
    request: Request,
    id: Annotated[int, PathVar(description="Rom internal id.", ge=1)],
) -> DetailedRomSchema:
    authorize_api_storage_operation(StorageOperation.EXTRACT, legacy_external_storage)

    """Promote a single-file ROM to a folder ROM in place.

    Keeps the same id and all relations; no rescan. A no-op (clean success) if
    the ROM is already folder-based. Returns 409 on a folder-name collision.
    """
    rom = db_rom_handler.get_rom(id)
    if not rom:
        raise RomNotFoundInDatabaseException(id)

    assert_rom_visible(request, rom)

    try:
        rom = await promote_single_file_to_folder(rom)
    except RomAlreadyExistsException as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc

    return DetailedRomSchema.from_orm_with_request(rom, request)


@protected_route(
    router.put,
    "/{id}/props",
    [Scope.ROMS_USER_WRITE],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def update_rom_user(
    request: Request,
    id: Annotated[int, PathVar(description="Rom internal id.", ge=1)],
    data: Annotated[RomUserData, Body()],
    update_last_played: Annotated[
        bool, Query(description="Set last played timestamp to now.")
    ] = False,
    remove_last_played: Annotated[
        bool, Query(description="Clear the last played timestamp.")
    ] = False,
) -> RomUserSchema:
    """Update rom data associated to the current user."""
    rom = db_rom_handler.get_rom(id)

    if not rom:
        raise RomNotFoundInDatabaseException(id)

    assert_rom_visible(request, rom)

    db_rom_user = db_rom_handler.get_rom_user(
        id, request.user.id
    ) or db_rom_handler.add_rom_user(id, request.user.id)

    if update_last_played and remove_last_played:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="update_last_played and remove_last_played are mutually exclusive.",
        )

    cleaned_data = data.model_dump(exclude_unset=True)

    if update_last_played:
        cleaned_data.update({"last_played": datetime.now(timezone.utc)})
    elif remove_last_played:
        cleaned_data.update({"last_played": None})

    rom_user = db_rom_handler.update_rom_user(db_rom_user.id, cleaned_data)

    if "hidden" in cleaned_data:
        db_rom_handler.invalidate_filter_values_cache()

    if STATUS_MEMBERSHIP_FIELDS & cleaned_data.keys():
        refresh_affected_smart_collections([id], membership_only=True)

    return RomUserSchema.model_validate(rom_user)
