# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from .base import *
from .base import _close_zip_sources, _resolve_capability_cached_zip
from .files import _mapped_chunks, _mapped_http_error, _range_bounds
from .shared import *


async def _deliver_rom_content(
    request: Request,
    rom: Rom,
    files,
    file_name: str,
    hidden_folder: bool,
):
    if len(files) == 1:
        try:
            context, access, size = preflight_mapped_download(
                rom, files[0], first_use_operation="play"
            )
        except MappedReadError as error:
            raise _mapped_http_error(error) from None
        try:
            bounds = _range_bounds(request.headers.get("range"), size)
        except HTTPException:
            access.close()
            raise
        start, end = bounds if bounds is not None else (0, max(size - 1, 0))
        content_length = end - start + 1 if size else 0
        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_length),
            "Content-Disposition": f'attachment; filename="{files[0].file_name}"',
        }
        response_status = status.HTTP_200_OK
        if bounds is not None:
            response_status = status.HTTP_206_PARTIAL_CONTENT
            headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        if request.method == "HEAD":
            access.close()
            return Response(
                status_code=response_status,
                media_type="application/octet-stream",
                headers=headers,
            )
        return MappedContentResponse(
            _mapped_chunks(context, access, start, content_length),
            status_code=response_status,
            media_type="application/octet-stream",
            headers=headers,
        )

    items = [(rom, file, file.file_name_for_download(hidden_folder)) for file in files]
    try:
        sources = preflight_mapped_downloads(items)
    except MappedReadError as error:
        raise _mapped_http_error(error) from None
    has_m3u = rom.has_m3u_file()
    try:
        redirect_path = await _resolve_capability_cached_zip(
            str(rom.id),
            sources,
            hidden_folder=hidden_folder,
            m3u_content=None if has_m3u else generate_m3u_content(files, hidden_folder),
            m3u_filename=None if has_m3u else f"{file_name}.m3u",
            log_label=f"ROM {rom.id}",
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
        filename=f"{file_name}.zip",
    )


@protected_route(
    router.head,
    "/{id}/content/{file_name}",
    [] if DISABLE_DOWNLOAD_ENDPOINT_AUTH else [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def head_rom_content(
    request: Request,
    id: Annotated[int, PathVar(description="Rom internal id.", ge=1)],
    file_name: Annotated[str, PathVar(description="File name to download")],
    file_ids: Annotated[
        str | None,
        Query(
            description="Comma-separated list of file ids to download for multi-part roms."
        ),
    ] = None,
):
    """Retrieve head information for a rom file download."""

    rom = db_rom_handler.get_rom(id)

    if not rom:
        raise RomNotFoundInDatabaseException(id)

    assert_rom_visible(request, rom)

    files = rom.files
    if file_ids:
        file_id_values = {int(f.strip()) for f in file_ids.split(",") if f.strip()}
        files = [f for f in files if f.id in file_id_values]
    files.sort(key=lambda x: x.file_name)

    if not files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No files found for ROM {id}",
        )

    hidden_folder = safe_str_to_bool(request.query_params.get("hidden_folder", ""))
    return await _deliver_rom_content(request, rom, files, file_name, hidden_folder)


@protected_route(
    router.get,
    "/{id}/content/{file_name}",
    [] if DISABLE_DOWNLOAD_ENDPOINT_AUTH else [Scope.ROMS_READ],
    responses={status.HTTP_404_NOT_FOUND: {}},
)
async def get_rom_content(
    request: Request,
    id: Annotated[int, PathVar(description="Rom internal id.", ge=1)],
    file_name: Annotated[str, PathVar(description="Zip file output name")],
    file_ids: Annotated[
        str | None,
        Query(
            description="Comma-separated list of file ids to download for multi-part roms."
        ),
    ] = None,
):
    """Download a rom.

    This endpoint serves the content of the requested rom, as:
    - A single file for single file roms.
    - A zipped file for multi-part roms, including a .m3u file if applicable.
    """

    current_username = (
        request.user.username if request.user.is_authenticated else "unknown"
    )
    rom = db_rom_handler.get_rom(id)

    if not rom:
        raise RomNotFoundInDatabaseException(id)

    assert_rom_visible(request, rom)

    # https://muos.dev/help/addcontent#what-about-multi-disc-content
    hidden_folder = safe_str_to_bool(request.query_params.get("hidden_folder", ""))

    files = rom.files
    if file_ids:
        file_id_values = {int(f.strip()) for f in file_ids.split(",") if f.strip()}
        files = [f for f in files if f.id in file_id_values]
    files.sort(key=lambda x: x.file_name)

    if not files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No files found for ROM {id}",
        )

    log.info(
        f"User {hl(current_username, color=BLUE)} is downloading {hl(rom.fs_name)}"
    )
    return await _deliver_rom_content(request, rom, files, file_name, hidden_folder)
