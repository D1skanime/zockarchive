"""HTTP validation and mapping-bound preparation helpers for manifests."""

from pathlib import PurePosixPath
from typing import NoReturn

from fastapi import HTTPException, status

from endpoints.responses.folder_download import (
    is_shared_download_preparable,
)
from handler.database import db_storage_handler
from handler.filesystem.roms_handler import FSRomsHandler
from handler.filesystem.storage_resolver import normalize_relative_path
from handler.scan_folder_download import (
    prepare_shared_download_inventory,
)
from handler.storage.read_context import MappingReadContext
from logger.logger import log
from models.download_manifest import DownloadManifest, DownloadManifestStatus

_MAX_U64 = 2**64 - 1
_NOT_FOUND = "Download manifest not found"
_STATE_ERRORS = {
    DownloadManifestStatus.EXPIRED: (status.HTTP_410_GONE, "manifest_expired"),
    DownloadManifestStatus.REVOKED: (status.HTTP_410_GONE, "manifest_revoked"),
    DownloadManifestStatus.SOURCE_CHANGED: (
        status.HTTP_409_CONFLICT,
        "manifest_source_changed",
    ),
}
_CREATE_ERROR_CODES = {
    "manifest components are unavailable": "manifest_components_unavailable",
    "manifest member selection is unavailable": "manifest_members_unavailable",
    "manifest member selection is empty": "manifest_members_empty",
    "manifest components need source members": "manifest_source_members_unavailable",
    "manifest member hash evidence is unavailable": "manifest_hash_evidence_unavailable",
    "manifest folder inventory is unavailable": "manifest_folder_inventory_unavailable",
    "PC component manifest source is unavailable": "manifest_source_unavailable",
    "PC component manifest source changed": "manifest_source_changed",
}


def not_found() -> NoReturn:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=_NOT_FOUND)


def reject_manifest_create(rom_id: int, error: ValueError) -> NoReturn:
    """Expose a bounded cause only after the caller passed ROM visibility."""
    reason = str(error)
    log.warning("Download manifest rejected for visible ROM %s: %s", rom_id, reason)
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"code": _CREATE_ERROR_CODES.get(reason, "manifest_unavailable")},
    )


def mapped_rom_relative_path(rom, mapping) -> str:
    """Derive a safe ROM path relative to the selected mapping."""
    try:
        relative_path = PurePosixPath(rom.full_path).relative_to(
            PurePosixPath(mapping.relative_path)
        )
    except ValueError:
        raise ValueError("manifest folder inventory is unavailable") from None
    return normalize_relative_path(relative_path.as_posix())


async def prepare_shared_download_inventory_for_rom(rom) -> None:
    """Bind legacy preparation to the active mapping before source inspection."""
    mapping = db_storage_handler.path_mapping(rom.platform_id, rom.full_path)
    MappingReadContext(mapping.id, mapping.version).validate()
    mapped_handler = FSRomsHandler.for_mapping(
        mapping, mapped_rom_relative_path(rom, mapping)
    )
    await prepare_shared_download_inventory(rom, mapped_handler)


async def prepare_shared_download_inventory_if_needed(rom) -> bool:
    """Prepare folder inventory only when the mapped source still requires it."""
    if is_shared_download_preparable(rom):
        await prepare_shared_download_inventory_for_rom(rom)
        return True
    return False


def valid_manifest_or_error(manifest: DownloadManifest | None) -> DownloadManifest:
    if manifest is None:
        not_found()
    if manifest.status is not DownloadManifestStatus.VALID:
        status_code, code = _STATE_ERRORS[manifest.status]
        raise HTTPException(status_code=status_code, detail={"code": code})
    return manifest


def precondition_failed() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_412_PRECONDITION_FAILED,
        detail={"code": "snapshot_mismatch"},
    )


def range_not_satisfiable(size: int) -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_416_RANGE_NOT_SATISFIABLE,
        headers={"Content-Range": f"bytes */{size}"},
    )


def _parse_u64(value: str) -> int:
    if not value or not value.isascii() or not value.isdecimal():
        raise ValueError
    parsed = int(value)
    if parsed > _MAX_U64:
        raise ValueError
    return parsed


def transfer_range_bounds(value: str | None, size: int) -> tuple[int, int] | None:
    """Parse one RFC range without accepting overflows or multipart ranges."""
    if value is None:
        return None
    if size < 0 or size > _MAX_U64 or not value.startswith("bytes="):
        range_not_satisfiable(size)
    range_spec = value[6:]
    if "," in range_spec:
        range_not_satisfiable(size)
    start_text, separator, end_text = range_spec.partition("-")
    if not separator or size == 0:
        range_not_satisfiable(size)
    try:
        if start_text:
            start = _parse_u64(start_text)
            end = _parse_u64(end_text) if end_text else size - 1
        else:
            suffix = _parse_u64(end_text)
            if suffix == 0:
                raise ValueError
            start = max(size - suffix, 0)
            end = size - 1
    except ValueError:
        range_not_satisfiable(size)
    if start >= size or end < start:
        range_not_satisfiable(size)
    return start, min(end, size - 1)
