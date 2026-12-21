# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from fastapi import BackgroundTasks

from handler.database import db_download_manifest_handler
from handler.database.download_preparation_backfill import (
    backfill_download_preparation_classification,
)
from handler.database.download_source_evidence_preparation import (
    prepare_scanned_source_evidence,
)

from .base import *
from .base import _close_zip_sources, _resolve_capability_cached_zip
from .files import _mapped_http_error
from .shared import *


@protected_route(router.get, "/identifiers", [Scope.ROMS_READ])
def get_rom_identifiers(
    request: Request,
) -> list[int]:
    """Retrieve rom identifiers."""
    perms = get_permissions(request)
    db_roms = db_rom_handler.get_roms_scalar(
        user_id=request.user.id,
        only_fields=[Rom.id],
        hidden_platform_ids=perms.hidden_platform_ids,
        hidden_rom_ids=perms.hidden_rom_ids,
    )

    return [r.id for r in db_roms]


@protected_route(
    router.get,
    "/download",
    [Scope.ROMS_READ],
)
async def download_roms(
    request: Request,
    rom_ids: Annotated[
        str | None,
        Query(
            description="Comma-separated list of ROM IDs to download as a zip file.",
        ),
    ] = None,
    platform_id: Annotated[
        int | None,
        Query(description="Download every ROM in this platform as a zip file."),
    ] = None,
    collection_id: Annotated[
        int | None,
        Query(description="Download every ROM in this collection as a zip file."),
    ] = None,
    virtual_collection_id: Annotated[
        str | None,
        Query(
            description="Download every ROM in this virtual collection as a zip file.",
        ),
    ] = None,
    smart_collection_id: Annotated[
        int | None,
        Query(description="Download every ROM in this smart collection as a zip file."),
    ] = None,
    filename: Annotated[
        str | None,
        Query(
            description="Name for the zip file (optional).",
        ),
    ] = None,
):
    """Download a list of roms as a zip file."""

    current_username = (
        request.user.username if request.user.is_authenticated else "unknown"
    )
    perms = get_permissions(request)

    # Resolve the target ROM IDs
    if platform_id or collection_id or virtual_collection_id or smart_collection_id:
        rom_rows = db_rom_handler.get_roms_scalar(
            user_id=request.user.id,
            only_fields=[Rom.id],
            platform_ids=[platform_id] if platform_id else None,
            collection_id=collection_id,
            virtual_collection_id=virtual_collection_id,
            smart_collection_id=smart_collection_id,
            hidden_platform_ids=list(perms.hidden_platform_ids),
            hidden_rom_ids=list(perms.hidden_rom_ids),
        )
        rom_id_list = list(dict.fromkeys(rom.id for rom in rom_rows))
    elif rom_ids:
        # Parse comma-separated string into list of integers
        try:
            rom_id_list = [int(id.strip()) for id in rom_ids.split(",") if id.strip()]
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid ROM ID format. Must be comma-separated integers.",
            ) from e
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No ROM IDs or platform/collection selector provided",
        )

    if not rom_id_list:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No ROMs found to download",
        )

    rom_objects = db_rom_handler.get_roms_by_ids(rom_id_list)

    # Drop roms hidden from the caller so they can't be pulled by direct id.
    if request.user.is_authenticated:
        rom_objects = [
            rom for rom in rom_objects if perms.can_see_rom(rom.id, rom.platform_id)
        ]

    if not rom_objects:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No ROMs found with the provided IDs",
        )

    # Check if all requested ROMs were found
    found_ids = {rom.id for rom in rom_objects}
    missing_ids = set(rom_id_list) - found_ids
    if missing_ids:
        log.warning(
            f"User {hl(current_username, color=BLUE)} requested ROMs with IDs {missing_ids} that were not found"
        )

    log.info(
        f"User {hl(current_username, color=BLUE)} is downloading {len(rom_objects)} ROMs as zip"
    )

    items = [
        (rom, file, file.full_path)
        for rom in rom_objects
        for file in sorted(rom.files, key=lambda item: item.file_name)
    ]
    try:
        sources = preflight_mapped_downloads(items)
    except MappedReadError as error:
        raise _mapped_http_error(error) from None
    all_entries = [source.entry for source in sources]

    if filename:
        file_name = sanitize_filename(filename)
    else:
        content_summary = "\n".join(
            f"{e.download_name}:{e.file_size_bytes}" for e in all_entries
        ).encode()
        file_name = f"{len(rom_objects)} ROMs ({crc32_to_hex(binascii.crc32(content_summary))}).zip"

    try:
        redirect_path = await _resolve_capability_cached_zip(
            get_bulk_namespace([r.id for r in rom_objects]),
            sources,
            log_label=f"bulk download ({len(rom_objects)} ROMs)",
        )
    finally:
        _close_zip_sources(sources)
    if redirect_path is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "zip_generation_failed"},
        )
    return FileRedirectResponse(download_path=redirect_path, filename=file_name)


@protected_route(
    router.get,
    "/by-metadata-provider",
    [] if DISABLE_DOWNLOAD_ENDPOINT_AUTH else [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_400_BAD_REQUEST: {}},
)
def get_rom_by_metadata_provider(
    request: Request,
    igdb_id: Annotated[int | None, Query(description="IGDB ID to search by")] = None,
    moby_id: Annotated[
        int | None, Query(description="MobyGames ID to search by")
    ] = None,
    ss_id: Annotated[
        int | None, Query(description="ScreenScraper ID to search by")
    ] = None,
    ra_id: Annotated[
        int | None, Query(description="RetroAchievements ID to search by")
    ] = None,
    launchbox_id: Annotated[
        int | None, Query(description="LaunchBox ID to search by")
    ] = None,
    hasheous_id: Annotated[
        int | None, Query(description="Hasheous ID to search by")
    ] = None,
    tgdb_id: Annotated[int | None, Query(description="TGDB ID to search by")] = None,
    flashpoint_id: Annotated[
        str | None, Query(description="Flashpoint ID to search by")
    ] = None,
    hltb_id: Annotated[int | None, Query(description="HLTB ID to search by")] = None,
) -> DetailedRomSchema:
    """Retrieve a rom by metadata ID."""

    if (
        not igdb_id
        and not moby_id
        and not ss_id
        and not ra_id
        and not launchbox_id
        and not hasheous_id
        and not tgdb_id
        and not flashpoint_id
        and not hltb_id
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one metadata ID must be provided",
        )

    rom = db_rom_handler.get_rom_by_metadata_id(
        igdb_id=igdb_id,
        moby_id=moby_id,
        ss_id=ss_id,
        ra_id=ra_id,
        launchbox_id=launchbox_id,
        hasheous_id=hasheous_id,
        tgdb_id=tgdb_id,
        flashpoint_id=flashpoint_id,
        hltb_id=hltb_id,
    )

    not_found_detail = "ROM not found with given metadata IDs"
    if not rom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=not_found_detail
        )

    assert_rom_visible(request, rom, not_found_detail=not_found_detail)

    return DetailedRomSchema.from_orm_with_request(rom, request)


@protected_route(
    router.get,
    "/by-hash",
    [] if DISABLE_DOWNLOAD_ENDPOINT_AUTH else [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}, status.HTTP_400_BAD_REQUEST: {}},
)
def get_rom_by_hash(
    request: Request,
    crc_hash: Annotated[str | None, Query(description="CRC hash value")] = None,
    md5_hash: Annotated[str | None, Query(description="MD5 hash value")] = None,
    sha1_hash: Annotated[str | None, Query(description="SHA1 hash value")] = None,
    ra_hash: Annotated[
        str | None, Query(description="RetroAchievements hash value")
    ] = None,
) -> DetailedRomSchema:
    if not crc_hash and not md5_hash and not sha1_hash and not ra_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one metadata hash value must be provided",
        )

    rom = db_rom_handler.get_rom_by_hash(
        crc_hash=crc_hash,
        md5_hash=md5_hash,
        sha1_hash=sha1_hash,
        ra_hash=ra_hash,
    )

    not_found_detail = "No ROM or file found with given hash values"
    if not rom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=not_found_detail
        )

    assert_rom_visible(request, rom, not_found_detail=not_found_detail)

    return DetailedRomSchema.from_orm_with_request(rom, request)


@protected_route(router.get, "/filters", [Scope.ROMS_READ])
async def get_rom_filters(request: Request) -> RomFiltersDict:
    from handler.database import db_rom_handler

    filters = db_rom_handler.get_rom_filters()
    # trunk-ignore(mypy/typeddict-item)
    return RomFiltersDict(**filters)


@protected_route(
    router.get,
    "/{id}/simple",
    [] if DISABLE_DOWNLOAD_ENDPOINT_AUTH else [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
def get_rom_simple(
    request: Request,
    id: Annotated[int, PathVar(description="Rom internal id.", ge=1)],
) -> SimpleRomSchema:
    """Retrieve a rom by ID with the lightweight schema — no eager-loaded
    `user_saves` / `user_states` / `user_screenshots` / `user_collections` /
    `all_user_notes` arrays. Designed for the v2 gallery card which only
    needs the indicator flags (`has_notes`, `ra_id`, status, etc.) already
    present on `SimpleRomSchema`. The full `DetailedRomSchema` is only
    fetched on user-driven detail interactions (game details page, quick-
    note dialog open, achievements panel)."""

    rom = db_rom_handler.get_rom_simple(id)

    if not rom:
        raise RomNotFoundInDatabaseException(id)

    assert_rom_visible(request, rom)

    return SimpleRomSchema.from_orm_with_request(rom, request)


@protected_route(
    router.get,
    "/{id}",
    [] if DISABLE_DOWNLOAD_ENDPOINT_AUTH else [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
def get_rom(
    request: Request,
    id: Annotated[int, PathVar(description="Rom internal id.", ge=1)],
    background_tasks: BackgroundTasks,
    metadata_locale: Annotated[
        str | None, Query(description="Preferred UI locale for catalog text.")
    ] = None,
) -> DetailedRomSchema:
    """Retrieve a ROM and continue any legacy download preparation off-request."""

    rom = db_rom_handler.get_rom(id)

    if not rom:
        raise RomNotFoundInDatabaseException(id)

    assert_rom_visible(request, rom)

    if backfill_download_preparation_classification(rom.id):
        rom = db_rom_handler.get_rom(id)
        if rom is None:
            raise RomNotFoundInDatabaseException(id)
    # Evidence is intentionally deferred until after the detail response.
    # Opening the selection dialog only consumes the resulting persisted state.
    background_tasks.add_task(
        prepare_scanned_source_evidence, db_download_manifest_handler, rom.id
    )

    return DetailedRomSchema.from_orm_with_request(
        rom, request, metadata_locale=metadata_locale
    )
