"""Authorized scan evidence operations used by the ROM handler facade."""

import stat
from pathlib import PurePosixPath

from exceptions.storage_exceptions import (
    MissingStorageTargetError,
    StorageResolutionError,
)

from .storage_policy import ExternalStorageDescriptor, StorageOperation


def source_directory_identity(handler, relative_path: str) -> dict[str, int] | None:
    """Return one mapped directory fact without widening scan authority."""
    if handler._inventory_mapping_id is None:
        return None
    storage = handler.storage
    if not isinstance(storage, ExternalStorageDescriptor):
        return None
    try:
        with handler.open_access(StorageOperation.STAT, relative_path) as source:
            metadata = source.stat()
    except (OSError, StorageResolutionError):
        return None
    if not stat.S_ISDIR(metadata.st_mode):
        return None
    return {
        "storage_root_id": storage.root_id,
        "device": metadata.st_dev,
        "inode": metadata.st_ino,
    }


async def read_ps3_param_sfo(
    handler, *, rom_fs_path: str, rom_fs_name: str
) -> bytes | None:
    """Read bounded optional PS3 evidence through the active read capability."""
    logical_path = PurePosixPath(rom_fs_path, rom_fs_name, "PS3_GAME", "PARAM.SFO")
    if logical_path.is_absolute() or ".." in logical_path.parts:
        return None
    root = PurePosixPath(handler._logical_root)
    try:
        relative_path = (
            logical_path.relative_to(root).as_posix()
            if root.parts
            else logical_path.as_posix()
        )
    except ValueError:
        return None
    try:
        with handler.open_rom_read(relative_path) as capability:
            with capability.binary_file() as source:
                return source.read(64 * 1024 + 1)
    except MissingStorageTargetError:
        return None
