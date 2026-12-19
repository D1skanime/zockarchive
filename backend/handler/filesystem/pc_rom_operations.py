"""PC source and component operations behind handler-provided storage access."""

import asyncio
import hashlib
import os
from collections.abc import Callable
from io import BytesIO
from pathlib import PurePosixPath
from typing import Any

from PIL import Image, UnidentifiedImageError

from handler.scan_inventory_contracts import InventoryEvidence
from models.rom import Rom, RomComponent, RomComponentManifestMember

from .download_classification import classify_download_component
from .download_manifest_paths import manifest_member_source_path_for_root
from .folder_download import build_folder_download_component
from .pc_scan_inventory import (
    InventoryIncomplete,
    async_collect_folder_inventory,
    classify_components,
)
from .storage_access import directory_signature
from .storage_policy import StorageOperation

PC_LOCAL_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
PC_LOCAL_IMAGE_FORMATS = {
    "PNG": "png",
    "JPEG": "jpg",
    "WEBP": "webp",
}


def is_pc_component_image(member: RomComponentManifestMember) -> bool:
    return (
        PurePosixPath(member.relative_path).suffix.lower() in PC_LOCAL_IMAGE_EXTENSIONS
    )


def read_pc_component_image(
    rom: Rom,
    member: RomComponentManifestMember,
    *,
    open_rom_read: Callable[[str], Any],
) -> tuple[bytes, str]:
    """Read and validate one direct manifest image without modifying its source."""
    if not is_pc_component_image(member):
        raise ValueError("PC local media must be a direct PNG, JPEG, or WebP file")
    relative_path = PurePosixPath(member.relative_path)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError("PC local media path is invalid")

    source_path = f"{rom.fs_path}/{rom.fs_name}/{relative_path.as_posix()}"
    with open_rom_read(source_path) as source:
        content = source.read()
    if hashlib.sha256(content).hexdigest() != member.sha256:
        raise ValueError("PC local media source changed since the last scan")

    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
            image_type = PC_LOCAL_IMAGE_FORMATS.get(image.format or "")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("PC local media is not a decodable image") from exc
    if image_type is None:
        raise ValueError("PC local media is not a PNG, JPEG, or WebP image")
    return content, image_type


def pc_component_member_path(
    logical_root: str, rom: Rom, member: RomComponentManifestMember
) -> str:
    return manifest_member_source_path_for_root(logical_root, rom, member)


def pc_game_path(logical_root: str, rom: Rom) -> str:
    if logical_root and rom.fs_path == logical_root:
        return rom.fs_name
    return "/".join(part for part in (rom.fs_path, rom.fs_name) if part)


def pc_inventory_access(
    operation: StorageOperation,
    relative_path: str,
    *,
    mapping_id: int | None,
    mapping_revision: int,
    inventory_prefix: str,
    open_access: Callable[[StorageOperation, str], Any],
):
    """Open mapped inventory sources at their captured mapping revision."""
    if mapping_id is not None:
        from handler.storage.read_context import MappingReadContext

        context = MappingReadContext(mapping_id, mapping_revision)
        relative_path = "/".join(
            part for part in (inventory_prefix, relative_path) if part
        )
        return context.open(operation, relative_path)
    return open_access(operation, relative_path)


async def get_folder_inventory(
    inventory_access: Callable[[StorageOperation, str], Any],
    game_path: str,
) -> InventoryEvidence:
    """Collect bounded evidence before any folder becomes downloadable."""
    return await async_collect_folder_inventory(inventory_access, game_path)


async def get_folder_download_component(
    handler: Any, rom: Rom, inventory: InventoryEvidence | None
) -> RomComponent:
    """Delegate one folder attachment through the established component builder."""
    return await build_folder_download_component(handler, rom, inventory)


async def get_pc_components(
    rom: Rom,
    inventory: InventoryEvidence | None,
    *,
    get_inventory: Callable[[Rom], Any],
    inventory_access: Callable[[StorageOperation, str], Any],
    game_path: str,
    reusable_hashes: dict[tuple[str, str], str] | None = None,
) -> list[RomComponent]:
    """Build component manifests from complete, stable inventory evidence."""
    evidence = inventory if inventory is not None else await get_inventory(rom)
    groups = classify_components(evidence)

    def build() -> list[RomComponent]:
        from handler.scan_operation_worker import check_worker_boundary

        components: list[RomComponent] = []
        for group in groups:
            members: list[RomComponentManifestMember] = []
            for entry in group.members:
                check_worker_boundary()
                sha256 = (reusable_hashes or {}).get(
                    (group.relative_path, entry.relative_path)
                )
                if sha256 is None:
                    file_path = f"{game_path}/{entry.relative_path}"
                    with inventory_access(StorageOperation.HASH, file_path) as source:
                        before = os.fstat(source.fileno())
                        if (
                            before.st_size,
                            before.st_mtime_ns,
                            before.st_ctime_ns,
                            before.st_dev,
                            before.st_ino,
                        ) != (
                            entry.size,
                            entry.mtime_ns,
                            entry.ctime_ns,
                            entry.device,
                            entry.inode,
                        ):
                            raise InventoryIncomplete("unstable_file")
                        sha256 = source.hash("sha256")
                        if directory_signature(before) != directory_signature(
                            os.fstat(source.fileno())
                        ):
                            raise InventoryIncomplete("unstable_file")
                members.append(
                    RomComponentManifestMember(
                        relative_path=entry.relative_path,
                        size_bytes=entry.size,
                        sha256=sha256,
                    )
                )
            components.append(
                classify_download_component(
                    RomComponent(
                        relative_path=group.relative_path,
                        kind=group.kind,
                        manifest_members=members,
                    )
                )
            )
        return components

    return await asyncio.to_thread(build)
