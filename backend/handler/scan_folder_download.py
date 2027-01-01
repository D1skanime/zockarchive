"""Folder-download reconciliation at the authorized shared-download boundary."""

import asyncio

from exceptions.storage_read import MappedReadError
from handler.database import db_download_manifest_handler, db_rom_handler
from handler.database.download_source_evidence_preparation import (
    prepare_scanned_source_evidence,
    reusable_folder_member_hashes,
)
from handler.filesystem import get_fs_rom_handler
from handler.filesystem.folder_download import (
    SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES,
    build_shared_download_component,
)
from handler.filesystem.pc_scan_inventory import InventoryIncomplete
from handler.filesystem.scan_media_publication import ScanMediaBatch
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from logger.logger import log
from models.rom import Rom, RomComponentKind

LOGGER_MODULE_NAME = {"module_name": "scan"}

# Retain the established import and monkeypatch seam while all folder sources
# share one platform-neutral implementation.
build_ps3_download_component = build_shared_download_component


def shared_download_scan_allowed(
    metadata_only: bool,
    has_windows_quick_context: bool,
    platform_slug: str,
    scan_type: str,
) -> bool:
    """Authorize scan inventory without duplicating source eligibility."""
    if metadata_only or has_windows_quick_context:
        return False
    return platform_slug in (UPS.PS3, UPS.WIN) or scan_type != "quick"


def _is_shared_download_inventory_eligible(rom: Rom, *, platform_slug: str) -> bool:
    """Build authoritative inventory for supported sources, never UI estimates.

    Small multi-file PS3 games can qualify only after the builder has counted
    their complete members, so that established console source enters this
    existing scan path without broadening other platform scans.
    The response and manifest boundary still decides actual eligibility.
    """
    if platform_slug == UPS.PS3:
        return True
    if platform_slug == UPS.WIN:
        return rom.has_simple_single_file
    return (
        rom.fs_size_bytes is not None
        and rom.fs_size_bytes >= SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES
    )


async def reconcile_shared_download_inventory(rom: Rom, resource_storage) -> None:
    """Replace manifest membership only after its source inventory is verified."""
    try:
        handler = get_fs_rom_handler()
        inventory = await handler.get_folder_inventory(rom)
        reusable_hashes = reusable_folder_member_hashes(rom.id, inventory.observations)
        folder_component = await build_ps3_download_component(
            handler, rom, inventory, reusable_hashes
        )
    except (InventoryIncomplete, MappedReadError, OSError, ValueError) as exc:
        log.warning(
            "Folder download inventory unavailable for %s: %s",
            rom.fs_name,
            exc,
            extra=LOGGER_MODULE_NAME,
        )
        folder_component = None
    retained_components = [
        component
        for component in rom.components
        if component.kind is not RomComponentKind.FOLDER
    ]
    scanned_components = (
        [*retained_components, folder_component]
        if folder_component is not None
        else retained_components
    )
    with ScanMediaBatch(rom.id, rom.platform_id, resource_storage) as unit:
        unit.publish_and_associate(
            lambda session: db_rom_handler.sync_rom_components(
                rom.id,
                scanned_components,
                session=session,
            )
        )
    await asyncio.to_thread(
        prepare_scanned_source_evidence, db_download_manifest_handler, rom.id
    )


async def reconcile_scanned_shared_download_inventory(
    rom: Rom,
    platform_slug: str,
    scan_context: bool | tuple[bool, bool, str],
    resource_storage,
) -> None:
    """Publish inventory only from a scan source that can prove its membership."""
    if isinstance(scan_context, bool):
        is_authorized_scan = scan_context
    else:
        metadata_only, has_windows_quick_context, scan_type = scan_context
        is_authorized_scan = shared_download_scan_allowed(
            metadata_only, has_windows_quick_context, platform_slug, scan_type
        )
    if not is_authorized_scan or not _is_shared_download_inventory_eligible(
        rom, platform_slug=platform_slug
    ):
        return
    if platform_slug == UPS.WIN:
        rom = db_rom_handler.get_physical_rom(rom.id) or rom
    await reconcile_shared_download_inventory(rom, resource_storage)


async def ensure_shared_download_inventory(rom: Rom) -> None:
    """Validate complete persisted inventory before manifest issuance."""
    folder_components = [
        component
        for component in rom.components
        if component.kind is RomComponentKind.FOLDER
    ]
    if len(folder_components) != 1 or not folder_components[0].manifest_members:
        raise ValueError("manifest folder inventory is unavailable")
    if any(member.missing_from_fs for member in folder_components[0].manifest_members):
        raise ValueError("manifest folder inventory is unavailable")


async def prepare_shared_download_inventory(rom: Rom, mapped_handler) -> None:
    """Verify and reconcile one mapped legacy source at an authorized boundary.

    The caller owns visibility and mapping-revision validation. This function
    never selects a storage path and publishes only the builder's verified
    FOLDER component through the normal component reconciliation transaction.
    """
    inventory = await mapped_handler.get_folder_inventory(rom)
    reusable_hashes = reusable_folder_member_hashes(rom.id, inventory.observations)
    folder_component = await build_shared_download_component(
        mapped_handler, rom, inventory, reusable_hashes
    )
    retained_components = [
        component
        for component in rom.components
        if component.kind is not RomComponentKind.FOLDER
    ]
    db_rom_handler.sync_rom_components(rom.id, [*retained_components, folder_component])
    await asyncio.to_thread(
        prepare_scanned_source_evidence, db_download_manifest_handler, rom.id
    )
