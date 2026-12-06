"""Compatibility facade for scan orchestration.

The scan pipeline keeps provider ordering and durable catalog writes in one
implementation module while callers retain the established import path.
"""

from .scan_metadata_assets import _scan_asset, scan_save, scan_screenshot, scan_state
from .scan_metadata_discovery import (
    _is_steam_only_windows_igdb_recovery,
    _steam_scan_current,
    _windows_igdb_lookup_name,
    auto_link_parent_listed_steam_dlc_components,
    auto_link_pc_dlc_components,
    execute_mapped_scan,
    get_main_platform_igdb_id,
    get_priority_ordered_metadata_sources,
    persist_soundtrack_cover,
    process_pc_automation_after_scan,
    scan_firmware,
    scan_platform,
)
from .scan_metadata_fields import _apply_metadata_handler_fields
from .scan_metadata_pipeline import scan_rom
from .scan_types import MappedScanCommand, MetadataSource, ScanType

__all__ = [
    "MappedScanCommand",
    "MetadataSource",
    "ScanType",
    "_apply_metadata_handler_fields",
    "_is_steam_only_windows_igdb_recovery",
    "_scan_asset",
    "_steam_scan_current",
    "_windows_igdb_lookup_name",
    "auto_link_parent_listed_steam_dlc_components",
    "auto_link_pc_dlc_components",
    "execute_mapped_scan",
    "get_main_platform_igdb_id",
    "get_priority_ordered_metadata_sources",
    "persist_soundtrack_cover",
    "process_pc_automation_after_scan",
    "scan_firmware",
    "scan_platform",
    "scan_rom",
    "scan_save",
    "scan_screenshot",
    "scan_state",
]
