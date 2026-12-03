"""Small asset scan operations kept separate from metadata orchestration."""

from __future__ import annotations

from handler.filesystem import fs_asset_handler, fs_resource_handler
from models.assets import Save, Screenshot, State
from models.user import User


async def _scan_asset(
    file_name: str, asset_path: str, should_hash: bool = False, handler=fs_asset_handler
):
    file_path = f"{asset_path}/{file_name}"
    file_size = await handler.get_file_size(file_path)

    result = {
        "file_path": asset_path,
        "file_name": file_name,
        "file_size_bytes": file_size,
    }

    if should_hash:
        result["content_hash"] = await handler.compute_content_hash(file_path)

    return result


async def scan_save(
    file_name: str,
    user: User,
    platform_fs_slug: str,
    rom_id: int,
    emulator: str | None = None,
    resource_path: str | None = None,
    storage_handler=None,
) -> Save:
    saves_path = fs_asset_handler.build_saves_file_path(
        user=user, platform_fs_slug=platform_fs_slug, rom_id=rom_id, emulator=emulator
    )
    saves_path = resource_path or saves_path
    scan_handler = storage_handler or (
        fs_resource_handler if resource_path else fs_asset_handler
    )
    scanned_asset = await _scan_asset(
        file_name, saves_path, should_hash=True, handler=scan_handler
    )
    return Save(**scanned_asset)


async def scan_state(
    file_name: str,
    user: User,
    platform_fs_slug: str,
    rom_id: int,
    emulator: str | None = None,
    resource_path: str | None = None,
    storage_handler=None,
) -> State:
    states_path = fs_asset_handler.build_states_file_path(
        user=user, platform_fs_slug=platform_fs_slug, rom_id=rom_id, emulator=emulator
    )
    states_path = resource_path or states_path
    scan_handler = storage_handler or (
        fs_resource_handler if resource_path else fs_asset_handler
    )
    scanned_asset = await _scan_asset(file_name, states_path, handler=scan_handler)
    return State(**scanned_asset)


async def scan_screenshot(
    file_name: str,
    user: User,
    platform_fs_slug: str,
    rom_id: int,
) -> Screenshot:
    screenshots_path = fs_asset_handler.build_screenshots_file_path(
        user=user, platform_fs_slug=platform_fs_slug, rom_id=rom_id
    )
    scanned_asset = await _scan_asset(file_name, screenshots_path)
    return Screenshot(**scanned_asset)
