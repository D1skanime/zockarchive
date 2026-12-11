# ruff: noqa: F401
import binascii
import json
import os
from contextlib import ExitStack
from datetime import datetime, timezone
from io import BytesIO
from pathlib import PurePath
from typing import Annotated, Any, Sequence, cast

import pydash
from fastapi import (
    Body,
    Depends,
    File,
    Form,
    HTTPException,
)
from fastapi import Path as PathVar
from fastapi import (
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import Response
from fastapi_pagination import resolve_params
from fastapi_pagination.limit_offset import LimitOffsetPage, LimitOffsetParams
from fastapi_pagination.types import GreaterEqualZero
from pydantic import BaseModel, Field
from sqlalchemy.orm import selectinload

from config import DISABLE_DOWNLOAD_ENDPOINT_AUTH
from decorators.auth import protected_route
from endpoints.responses.rom import (
    DetailedRomSchema,
    RomFiltersDict,
    RomUserSchema,
    SimpleRomSchema,
)
from endpoints.storage_policy import authorize_api_storage_operation
from exceptions.endpoint_exceptions import RomNotFoundInDatabaseException
from exceptions.fs_exceptions import RomAlreadyExistsException
from exceptions.storage_read import MappedReadError
from handler.auth.constants import Scope
from handler.auth.dependencies import assert_rom_visible, get_permissions
from handler.database import (
    db_collection_handler,
    db_rom_handler,
    db_save_handler,
    db_storage_handler,
)
from handler.database.base_handler import sync_session
from handler.filesystem import (
    fs_resource_handler,
    fs_rom_handler,
    legacy_external_storage,
    storage_composition,
)
from handler.filesystem.assets_handler import validate_image_upload
from handler.filesystem.storage_access import (
    DownloadCapability,
    OwnedDirectory,
    OwnedReplace,
    open_owned_access,
)
from handler.filesystem.storage_policy import (
    OwnedStorageKind,
    StorageOperation,
)
from handler.metadata import (
    meta_flashpoint_handler,
    meta_igdb_handler,
    meta_launchbox_handler,
    meta_moby_handler,
    meta_ra_handler,
    meta_ss_handler,
    meta_steam_handler,
)
from handler.metadata import rom_media as rm
from handler.metadata.launchbox_handler.media import populate_rom_specific_paths
from handler.metadata.ss_handler import add_ss_auth_to_url, get_preferred_media_types
from handler.metadata.ss_provider_selection import update_ss_provider
from handler.rom_conversion import promote_single_file_to_folder
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from models.rom import (
    Rom,
    RomComponent,
    RomComponentOwnedMedia,
    RomOwnedMediaRole,
    RomOwnedMediaState,
    RomOwnedMediaSurface,
    RomUserStatus,
    compute_name_sort_key,
)
from utils.database import safe_int, safe_str_to_bool
from utils.datetime import to_utc
from utils.filesystem import sanitize_filename
from utils.hashing import crc32_to_hex
from utils.m3u import generate_m3u_content
from utils.nginx import FileRedirectResponse
from utils.router import APIRouter
from utils.screenshots import continue_playing_screenshot
from utils.validation import ValidationError
from utils.zip_cache import (
    AuthorizedZipSource,
    ZipFileEntry,
    get_bulk_namespace,
    get_cache_key,
    get_cached_zip,
    get_zip_redirect_path,
    resolve_cached_zip,
)

from .catalog_removal import register_catalog_removal_route
from .download_archive_sets import router as download_archive_sets_router
from .files import (
    MappedContentResponse,
    _mapped_chunks,
    _mapped_http_error,
    _range_bounds,
    preflight_mapped_download,
)
from .files import router as files_router
from .manual import router as manual_router
from .manual_match import capture_previous_metadata_assignments, finalize_manual_match
from .media import PROVIDER_MEDIA_CONFLICT_RESPONSE, provider_media_conflict
from .media import router as media_router
from .notes import router as notes_router
from .patch import router as patch_router
from .pc_automation import router as pc_automation_router
from .pc_component_resources import router as pc_component_resources_router
from .pc_metadata import router as pc_metadata_router
from .screenshot import router as screenshot_router
from .soundtrack import router as soundtrack_router
from .upload import router as upload_router
from .version_conflict import (
    ROM_VERSION_CONFLICT_RESPONSE,
    raise_stale_version_conflict,
)


async def _resolve_capability_cached_zip(
    namespace: str,
    sources: list[AuthorizedZipSource],
    *,
    hidden_folder: bool = False,
    m3u_content: bytes | None = None,
    m3u_filename: str | None = None,
    log_label: str,
):
    entries = [source.entry for source in sources]
    cache = storage_composition.owned[OwnedStorageKind.CACHE]
    try:
        with cast(
            OwnedDirectory,
            open_owned_access(cache, StorageOperation.MKDIR, namespace),
        ) as directory:
            directory.mkdir()
    except Exception:  # nosec B110
        pass
    cache_key = get_cache_key(namespace, entries, hidden_folder)
    if get_cached_zip(namespace, cache_key) is not None:
        return get_zip_redirect_path(namespace, cache_key)
    with ExitStack() as stack:
        destination = cast(
            OwnedReplace,
            stack.enter_context(
                open_owned_access(
                    cache,
                    StorageOperation.OVERWRITE,
                    f"{namespace}/{cache_key}.zip",
                )
            ),
        )
        return await resolve_cached_zip(
            namespace,
            sources,
            destination,
            hidden_folder=hidden_folder,
            m3u_content=m3u_content,
            m3u_filename=m3u_filename,
            log_label=log_label,
        )


def _mapped_relative_path(full_path: str) -> str:
    parts = PurePath(full_path).parts
    if len(parts) < 2:
        return parts[0] if parts else ""
    return PurePath(*parts[1:]).as_posix()


def preflight_mapped_downloads(items) -> list[AuthorizedZipSource]:
    """Open every required source before response construction."""
    from handler.storage.read_context import MappingReadContext

    sources: list[AuthorizedZipSource] = []
    try:
        for rom, file, download_name in items:
            mapping = db_storage_handler.path_mapping(rom.platform_id, file.full_path)
            context = MappingReadContext(mapping.id, mapping.version)
            access = cast(
                DownloadCapability,
                context.open(
                    StorageOperation.DOWNLOAD,
                    _mapped_relative_path(file.full_path),
                    first_use_operation="download",
                ),
            )
            try:
                stat = os.fstat(access.fileno())
                context.boundary()
            except Exception:
                access.close()
                raise
            sources.append(
                AuthorizedZipSource(
                    entry=ZipFileEntry(
                        download_name=download_name,
                        mapping_id=mapping.id,
                        expected_mapping_revision=mapping.version,
                        logical_path=_mapped_relative_path(file.full_path),
                        file_size_bytes=stat.st_size,
                        updated_at_epoch=file.updated_at.timestamp(),
                    ),
                    context=context,
                    access=access,
                )
            )
    except Exception:
        _close_zip_sources(sources)
        raise
    return sources


def _close_zip_sources(sources: list[AuthorizedZipSource]) -> None:
    for source in sources:
        source.access.close()


router = APIRouter(
    prefix="/roms",
    tags=["roms"],
)
router.include_router(upload_router)
router.include_router(files_router)
router.include_router(download_archive_sets_router)
router.include_router(manual_router)
router.include_router(media_router)
router.include_router(soundtrack_router)
router.include_router(screenshot_router)
router.include_router(notes_router)
router.include_router(patch_router)
router.include_router(pc_metadata_router)
router.include_router(pc_automation_router)
router.include_router(pc_component_resources_router)

# RomUser fields the statuses filter branches on.
STATUS_MEMBERSHIP_FIELDS = frozenset({"status", "now_playing", "backlogged", "hidden"})


def safe_int_or_none(value: Any) -> int | None:
    if value is None or value == "":
        return None

    return safe_int(value)


def refresh_affected_smart_collections(
    rom_ids: Sequence[int], membership_only: bool = False
) -> None:
    """Follow a change into the cached smart collection membership.

    The write has already been committed, so a stale count is the worst this
    can cost, and reporting it back as a failed write would be a lie.
    """
    try:
        db_collection_handler.refresh_smart_collections_for_roms(
            rom_ids, membership_only=membership_only
        )
    except Exception as e:
        log.error(f"Couldn't refresh smart collections for {rom_ids}: {e}")


register_catalog_removal_route(router, refresh_affected_smart_collections)
