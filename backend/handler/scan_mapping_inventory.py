"""Prepare authoritative mapping inventory facts before ROM identification."""

from handler.database import db_rom_handler
from handler.scan_collection_discovery import (
    collection_inventory,
    filesystem_identity,
)
from handler.scan_known_paths import present_known_nested_roms
from handler.scan_operation_checkpoint import current_checkpoint_command


def prepare_mapping_inventory(
    platform, entries, filesystem_scope_path, handler, rom_handler=None
):
    """Build one mapping-aware inventory without adding discovery authority."""
    from handler.scan_folder_execution import current_folder_entries

    folder_entries = current_folder_entries()
    if folder_entries is not None:
        # Missing reconciliation needs an independently fenced whole-scope proof.
        return folder_entries, True, [entry["fs_name"] for entry in folder_entries], {}
    entries, _ = collection_inventory(
        platform, entries, filesystem_scope_path, handler=handler
    )
    rom_handler = rom_handler or db_rom_handler
    mapping_inventory = current_checkpoint_command() is not None
    names = [entry["fs_name"] for entry in entries]
    missing_options = {}
    if filesystem_scope_path is None:
        known_nested = present_known_nested_roms(
            handler,
            platform.fs_slug,
            rom_handler.get_rom_filesystem_paths(platform.id),
        )
        names.extend(rom.fs_name for rom in known_nested)
        identities = {
            filesystem_identity(handler, platform, entry) for entry in entries
        }
        identities.update((rom.fs_path, rom.fs_name) for rom in known_nested)
        if mapping_inventory:
            missing_options = {"filesystem_identities": identities}
        rom_handler.mark_missing_roms(platform.id, names, **missing_options)
    return entries, mapping_inventory, names, missing_options
