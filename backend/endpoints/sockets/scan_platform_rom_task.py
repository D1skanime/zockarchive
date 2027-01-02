from __future__ import annotations

from contextlib import nullcontext

from handler.filesystem.roms_handler import FSRom
from logger.logger import log
from models.rom import Rom

_OWNED_CONTENT_TIMEOUT = "owned_content_verification_timeout"


def record_owned_content_timeout(platform, fs_rom, rom, db_rom_handler):
    """Keep the confirmed game result when generated-media proof times out."""
    from handler.scan_operation_checkpoint import record_checked_game

    if rom is None:
        rom = db_rom_handler.get_roms_by_fs_name(platform.id, {fs_rom["fs_name"]}).get(
            fs_rom["fs_name"]
        )
    if rom is not None:
        record_checked_game(rom, outcome="failed", cause_code=_OWNED_CONTENT_TIMEOUT)
        game = rom.fs_name
    else:
        game = fs_rom["fs_name"]
    log.warning(
        "Owned content verification timed out for game %s on platform %s",
        game,
        platform.custom_name or platform.name,
    )


def make_rom_scanner(
    *,
    scan_semaphore,
    folder_snapshot,
    quick_contexts,
    bind_windows_quick,
    identify_collection_game,
    identify_rom,
    platform,
    scan_type,
    roms_ids,
    metadata_sources,
    launchbox_remote_enabled,
    playmatch_enabled,
    metadata_locale,
    metadata_only,
    socket_manager,
    scan_stats,
    record_owned_content_timeout,
    db_rom_handler,
    emit_inventory_status,
):
    """Bind per-platform scan state while preserving candidate write guards."""

    async def scan_rom_with_semaphore(fs_rom: FSRom, rom: Rom | None) -> None:
        """Scan a single ROM with semaphore limiting"""
        from handler.filesystem.owned_content_proof import (
            OwnedContentProofRejected,
            owned_content_proof_timed_out,
        )

        async with scan_semaphore:
            from handler.scan_folder_write_guard import bind_folder_write_guard

            folder_guard = (
                bind_folder_write_guard(folder_snapshot, fs_rom, rom)
                if folder_snapshot is not None
                else nullcontext()
            )
            with bind_windows_quick(quick_contexts.get(id(fs_rom))), folder_guard:
                try:
                    await identify_collection_game(
                        fs_rom,
                        identify_rom,
                        platform=platform,
                        rom=rom,
                        scan_type=scan_type,
                        roms_ids=roms_ids,
                        metadata_sources=metadata_sources,
                        launchbox_remote_enabled=launchbox_remote_enabled,
                        playmatch_enabled=playmatch_enabled,
                        metadata_locale=metadata_locale,
                        metadata_only=metadata_only,
                        socket_manager=socket_manager,
                        scan_stats=scan_stats,
                    )
                except OwnedContentProofRejected as error:
                    if not owned_content_proof_timed_out(error):
                        raise
                    record_owned_content_timeout(platform, fs_rom, rom)
                    await scan_stats.increment(
                        socket_manager=socket_manager,
                        owned_content_proof_timeouts=1,
                    )
                    return
                quick = quick_contexts.get(id(fs_rom))
                if quick is not None and quick.binding is not None:
                    completed = db_rom_handler.get_physical_rom(quick.binding.rom_id)
                    if completed is not None:
                        await emit_inventory_status(
                            socket_manager,
                            quick,
                            completed,
                            existing_game=rom is not None,
                        )

    return scan_rom_with_semaphore
