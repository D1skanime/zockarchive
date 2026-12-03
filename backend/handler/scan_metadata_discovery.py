"""Discovery, platform, firmware, and PC automation scan operations."""

from __future__ import annotations

import asyncio
from collections.abc import Collection
from typing import Any

from config.config_manager import config_manager as cm
from handler.database import db_platform_handler, db_rom_handler
from handler.database.scan_write_fence import (
    current_scan_write_context,
    require_scan_write_context,
)
from handler.filesystem import (
    fs_firmware_handler,
    fs_rom_handler,
    get_fs_rom_handler,
    legacy_external_storage,
    open_storage_access,
    use_fs_rom_handler,
)
from handler.filesystem.storage_policy import StorageOperation
from handler.metadata import (
    meta_flashpoint_handler,
    meta_hasheous_handler,
    meta_hltb_handler,
    meta_igdb_handler,
    meta_launchbox_handler,
    meta_libretro_handler,
    meta_moby_handler,
    meta_ra_handler,
    meta_ss_handler,
    meta_steam_handler,
    meta_tgdb_handler,
)
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.pc_automation import pc_automation_handler
from handler.metadata.pc_match_handler import pc_metadata_match_handler
from handler.metadata.steam_handler import COMPACT_TITLE_BOUNDARY
from handler.metadata.steam_merge import normalize_steam
from handler.scan_types import MappedScanCommand, MetadataSource, ScanType
from handler.storage.read_context import MappingReadContext
from logger.formatter import BLUE, LIGHTYELLOW
from logger.formatter import highlight as hl
from logger.logger import log
from models.firmware import Firmware
from models.platform import Platform
from models.rom import Rom, RomComponent, RomComponentKind, RomFile, RomFileCategory
from utils import emoji
from utils.audio_tags import persist_embedded_cover, remove_persisted_cover

LOGGER_MODULE_NAME = {"module_name": "scan"}


def auto_link_pc_dlc_components(rom: Rom, components: list[RomComponent]) -> None:
    """Persist only unambiguous DLC links from the parent's cached IGDB relations."""
    for component in components:
        if (
            component.kind != RomComponentKind.DLC
            or getattr(component.component_metadata, "igdb_id", None) is not None
        ):
            continue
        candidate = pc_metadata_match_handler.find_unique_related_igdb_candidate(
            rom, component
        )
        if candidate is None:
            continue
        db_rom_handler.apply_pc_component_metadata_candidate(
            rom.id,
            component.id,
            component.updated_at,
            candidate.provider,
            candidate.fields,
        )


async def auto_link_parent_listed_steam_dlc_components(
    rom: Rom, *, link_missing: bool = True
) -> None:
    """Refresh linked DLC metadata and optionally attach new Steam identities."""
    for component in getattr(rom, "components", []):
        if component.kind != RomComponentKind.DLC:
            continue
        metadata = component.component_metadata
        steam_id = getattr(metadata, "steam_id", None)
        if steam_id is None and not link_missing:
            continue
        if steam_id is not None and getattr(metadata, "steam_metadata", None):
            continue
        candidate: Any
        if steam_id is not None:
            candidate = await meta_steam_handler.get_rom_by_id(
                steam_id,
                platform_slug=rom.platform_slug,
            )
        else:
            candidate = await pc_metadata_match_handler.fetch_parent_listed_steam_dlc(
                rom, component
            )
        if not candidate:
            continue
        current = {
            "name": getattr(metadata, "name", None),
            "summary": getattr(metadata, "summary", None),
            "steam_metadata": getattr(metadata, "steam_metadata", None),
            "metadata": {
                "main_developer": getattr(metadata, "main_developer", None),
                "publishers": getattr(metadata, "publishers", None),
                "pc_release_date": getattr(metadata, "pc_release_date", None),
            },
        }
        steam_data = normalize_steam(candidate, current)
        if steam_data:
            db_rom_handler.apply_pc_component_metadata_candidate(
                rom.id,
                component.id,
                component.updated_at,
                "steam",
                steam_data,
            )


async def process_pc_automation_after_scan(
    platform: Platform,
    scanned_rom: Rom,
    durable_rom: Rom,
    newly_added: bool,
) -> None:
    """Queue PC automation only from the final durable scan target."""
    if platform.slug != UPS.WIN:
        return

    refreshed_rom = db_rom_handler.get_rom(durable_rom.id)
    if refreshed_rom is None:
        return

    await pc_automation_handler.process_parent(refreshed_rom)
    refreshed_rom = db_rom_handler.get_rom(durable_rom.id)
    if refreshed_rom is None or not refreshed_rom.steam_id:
        return

    for component in getattr(refreshed_rom, "components", []):
        await pc_automation_handler.process_component(refreshed_rom, component)


async def execute_mapped_scan(command: MappedScanCommand, scan_batch):
    """Execute discovery against one immutable mapping revision.

    The caller owns RomM database, resource, asset, hash, cache, and scan-state
    outputs. Source access remains confined to the operation-bound capability.
    """
    require_scan_write_context()
    context = MappingReadContext(command.mapping_id, command.expected_revision)
    with context.open(StorageOperation.SCAN, first_use_operation="scan") as capability:
        entries = capability.scan()
        context.boundary()
        mapping = context.validate()
        mapped_handler = fs_rom_handler.for_mapping(mapping)
        with use_fs_rom_handler(mapped_handler):
            result = scan_batch(command, entries, context)
            if asyncio.iscoroutine(result):
                result = await result
    context.before_owned_write()
    context.before_response_commit()
    return result


def _windows_igdb_lookup_name(fs_name: str) -> str:
    name = get_fs_rom_handler().get_file_name_with_no_tags(fs_name)
    return COMPACT_TITLE_BOUNDARY.sub(" ", name) if " " not in name else name


def _is_steam_only_windows_igdb_recovery(
    platform_slug: str,
    steam_id: int | None,
    igdb_id: int | None,
    scan_type: ScanType,
    metadata_sources: Collection[str],
) -> bool:
    return (
        platform_slug == UPS.WIN
        and steam_id is not None
        and steam_id > 0
        and not igdb_id
        and scan_type is ScanType.UPDATE
        and MetadataSource.IGDB in metadata_sources
    )


def _steam_scan_current(rom: Rom) -> dict[str, Any]:
    metadatum = rom.metadatum
    return {
        "name": rom.name,
        "summary": rom.summary,
        "manual_metadata": rom.manual_metadata,
        "steam_metadata": rom.steam_metadata,
        "metadata": {
            "main_developer": metadatum.main_developer if metadatum else None,
            "publishers": metadatum.publishers if metadatum else None,
            "pc_release_date": metadatum.pc_release_date if metadatum else None,
        },
    }


def _apply_metadata_handler_fields(
    rom_attrs: dict[str, Any], handler_data: dict[str, Any]
) -> None:
    """Apply persisted provider fields while keeping derived media out of the model."""
    for key, field_value in handler_data.items():
        if key in {"url_artworks", "media", "metadata"}:
            continue
        if field_value:
            rom_attrs[key] = field_value


def get_main_platform_igdb_id(platform: Platform):
    cnfg = cm.get_config()

    if platform.fs_slug in cnfg.PLATFORMS_VERSIONS.keys():
        main_platform_slug = cnfg.PLATFORMS_VERSIONS[platform.fs_slug]
        main_platform = db_platform_handler.get_platform_by_fs_slug(main_platform_slug)
        if main_platform:
            main_platform_igdb_id = main_platform.igdb_id
        else:
            main_platform = meta_igdb_handler.get_platform(main_platform_slug)
            main_platform_igdb_id = main_platform["igdb_id"]
            if not main_platform_igdb_id:
                main_platform_igdb_id = platform.igdb_id
    else:
        main_platform_igdb_id = platform.igdb_id
    return main_platform_igdb_id


def get_priority_ordered_metadata_sources(
    metadata_sources: list[MetadataSource], priority_type: str = "metadata"
) -> list[MetadataSource]:
    """Get metadata sources ordered by priority from config

    Args:
        metadata_sources: List of available metadata sources
        priority_type: Priority list to use: "metadata", "artwork", or an artwork
            field name (e.g. "url_cover") that can carry a per-field override.

    Returns:
        List of metadata sources ordered by priority
    """
    cnfg = cm.get_config()

    if priority_type == "metadata":
        priority_order = cnfg.SCAN_METADATA_PRIORITY
    else:
        # Per-field artwork overrides win, otherwise fall back to the shared
        # artwork priority list.
        priority_order = cnfg.SCAN_ARTWORK_PRIORITY_OVERRIDES.get(
            priority_type, cnfg.SCAN_ARTWORK_PRIORITY
        )

    # Filter priority order to only include sources that are available
    ordered_sources = [
        MetadataSource(source)
        for source in priority_order
        if source in metadata_sources
    ]

    # Add any remaining sources that weren't in the priority list
    remaining_sources = [
        MetadataSource(source)
        for source in metadata_sources
        if source not in ordered_sources
    ]

    return ordered_sources + remaining_sources


def persist_soundtrack_cover(rom_file: RomFile, rom: Rom) -> None:
    """Persist a scanned soundtrack file's embedded cover and record its path on
    the track_meta row. No-op for non-soundtrack files or ones without a cover."""
    track_meta = rom_file.track_meta
    if not (rom_file.category == RomFileCategory.SOUNDTRACK and track_meta):
        return

    if current_scan_write_context() is not None:
        from utils.audio_tags import publish_scan_soundtrack_cover

        source = rom_file.full_path if track_meta.has_embedded_cover else None
        publish_scan_soundtrack_cover(rom_file, rom, source)
        return

    if not track_meta.has_embedded_cover:
        # The cover was stripped from the file since the last scan. Keep the
        # path when the unlink fails, so the next scan retries it rather than
        # stranding the file with nothing pointing at it.
        if track_meta.cover_path and remove_persisted_cover(track_meta.cover_path):
            db_rom_handler.upsert_track_meta(rom_file.id, rom.id, {"cover_path": None})
        return

    abs_audio_path = get_fs_rom_handler().validate_path(rom_file.full_path)
    cover_path = persist_embedded_cover(
        audio_full_path=str(abs_audio_path),
        platform_id=rom.platform_id,
        rom_id=rom.id,
        file_id=rom_file.id,
    )
    if cover_path:
        db_rom_handler.upsert_track_meta(
            rom_file.id, rom.id, {"cover_path": cover_path}
        )
    else:
        log.error(f"[audio_tags] cover persist failed for {abs_audio_path}")
        db_rom_handler.upsert_track_meta(
            rom_file.id, rom.id, {"has_embedded_cover": False}
        )


async def scan_platform(
    fs_slug: str,
    fs_platforms: list[str],
) -> Platform:
    """Get platform details

    Args:
        fs_slug: short name of the platform
    Returns
        Platform object
    """
    with open_storage_access(
        legacy_external_storage, StorageOperation.SCAN, ""
    ) as access:
        if not hasattr(access, "scan"):
            raise TypeError("scan storage access is unavailable")
        access.scan()
    platform_attrs: dict[str, Any] = {}
    platform_attrs["fs_slug"] = fs_slug

    cnfg = cm.get_config()
    swapped_platform_bindings = {v: k for k, v in cnfg.PLATFORMS_BINDING.items()}
    swapped_platform_versions = {v: k for k, v in cnfg.PLATFORMS_VERSIONS.items()}

    # Sometimes users change the name of the folder, so we try to match it with the config
    if fs_slug not in fs_platforms:
        log.warning(
            f"{hl(fs_slug)} not found in file system, trying to match via config",
            extra=LOGGER_MODULE_NAME,
        )
        if fs_slug in swapped_platform_bindings.keys():
            platform = db_platform_handler.get_platform_by_fs_slug(fs_slug)
            if platform:
                platform_attrs["fs_slug"] = swapped_platform_bindings[platform.slug]
        elif fs_slug in swapped_platform_versions.keys():
            platform = db_platform_handler.get_platform_by_fs_slug(fs_slug)
            if platform:
                platform_attrs["fs_slug"] = swapped_platform_versions[platform.slug]

    try:
        if fs_slug in cnfg.PLATFORMS_BINDING.keys():
            platform_attrs["slug"] = cnfg.PLATFORMS_BINDING[fs_slug]
        elif fs_slug in cnfg.PLATFORMS_VERSIONS.keys():
            platform_attrs["slug"] = cnfg.PLATFORMS_VERSIONS[fs_slug]
        else:
            platform_attrs["slug"] = fs_slug
    except (KeyError, TypeError, AttributeError):
        platform_attrs["slug"] = fs_slug

    igdb_platform = meta_igdb_handler.get_platform(platform_attrs["slug"])
    moby_platform = meta_moby_handler.get_platform(platform_attrs["slug"])
    ss_platform = meta_ss_handler.get_platform(platform_attrs["slug"])
    ra_platform = meta_ra_handler.get_platform(platform_attrs["slug"])
    launchbox_platform = meta_launchbox_handler.get_platform(platform_attrs["slug"])
    hasheous_platform = meta_hasheous_handler.get_platform(platform_attrs["slug"])
    tgdb_platform = meta_tgdb_handler.get_platform(platform_attrs["slug"])
    flashpoint_platform = meta_flashpoint_handler.get_platform(platform_attrs["slug"])
    hltb_platform = meta_hltb_handler.get_platform(platform_attrs["slug"])
    libretro_platform = meta_libretro_handler.get_platform(platform_attrs["slug"])

    platform_attrs["name"] = platform_attrs["slug"].replace("-", " ").title()
    platform_attrs.update(
        {
            **libretro_platform,
            **hltb_platform,
            **flashpoint_platform,
            **tgdb_platform,
            **hasheous_platform,
            **launchbox_platform,
            **ra_platform,
            **moby_platform,
            **ss_platform,
            **igdb_platform,
            "igdb_id": igdb_platform.get("igdb_id")
            or hasheous_platform.get("igdb_id")
            or None,
            "ra_id": ra_platform.get("ra_id") or hasheous_platform.get("ra_id") or None,
            "tgdb_id": moby_platform.get("tgdb_id")
            or hasheous_platform.get("tgdb_id")
            or tgdb_platform.get("tgdb_id")
            or None,
            "name": igdb_platform.get("name")
            or ss_platform.get("name")
            or moby_platform.get("name")
            or ra_platform.get("name")
            or launchbox_platform.get("name")
            or hasheous_platform.get("name")
            or tgdb_platform.get("name")
            or flashpoint_platform.get("name")
            or hltb_platform.get("name")
            or platform_attrs["slug"].replace("-", " ").title(),
            "url_logo": igdb_platform.get("url_logo")
            or tgdb_platform.get("url_logo")
            or "",
        }
    )

    if (
        platform_attrs["igdb_id"]
        or platform_attrs["moby_id"]
        or platform_attrs["ss_id"]
        or platform_attrs["ra_id"]
        or platform_attrs["launchbox_id"]
        or hasheous_platform["hasheous_id"]
        or tgdb_platform["tgdb_id"]
        or flashpoint_platform["flashpoint_id"]
        or hltb_platform["hltb_slug"]
        or libretro_platform["libretro_slug"]
    ):
        log.info(
            f"Folder {hl(platform_attrs['slug'])}[{hl(fs_slug, color=LIGHTYELLOW)}] identified as {hl(platform_attrs['name'], color=BLUE)} {emoji.EMOJI_VIDEO_GAME}",
            extra={"module_name": "scan"},
        )
    else:
        log.warning(
            f"Platform {hl(platform_attrs['slug'])} not identified {emoji.EMOJI_CROSS_MARK}",
            extra=LOGGER_MODULE_NAME,
        )

    platform_attrs["missing_from_fs"] = False
    return Platform(**platform_attrs)


async def scan_firmware(
    platform: Platform,
    file_name: str,
    firmware: Firmware | None = None,
) -> Firmware:
    firmware_path = fs_firmware_handler.get_firmware_fs_structure(platform.fs_slug)

    # Set default properties
    firmware_attrs = {
        "id": firmware.id if firmware else None,
        "platform_id": platform.id,
    }

    file_path = f"{firmware_path}/{file_name}"
    file_size = await fs_firmware_handler.get_file_size(file_path)

    firmware_attrs.update(
        {
            "file_path": firmware_path,
            "file_name": file_name,
            "file_size_bytes": file_size,
        }
    )

    file_hashes = await fs_firmware_handler.calculate_file_hashes(
        firmware_path=firmware_path,
        file_name=file_name,
    )

    firmware_attrs.update(**file_hashes)

    return Firmware(**firmware_attrs)
