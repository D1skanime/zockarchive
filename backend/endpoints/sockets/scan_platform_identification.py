from __future__ import annotations

import asyncio
from contextlib import nullcontext
from itertools import batched

import socketio  # type: ignore

from config import SCAN_WORKERS
from endpoints.responses.platform import PlatformSchema
from endpoints.sockets.scan_decisions import _identify_firmware, should_scan_rom
from endpoints.sockets.scan_media import _emit_scanning_rom
from endpoints.sockets.scan_rom_identification import _identify_rom
from endpoints.sockets.scan_runtime import STOP_SCAN_FLAG, ScanStats
from exceptions.fs_exceptions import FirmwareNotFoundException, RomsNotFoundException
from exceptions.socket_exceptions import ScanStoppedException
from handler.database import db_firmware_handler, db_platform_handler, db_rom_handler
from handler.filesystem import fs_firmware_handler, get_fs_rom_handler
from handler.filesystem.roms_handler import FSRom
from handler.metadata import meta_gamelist_handler
from handler.metadata.ss_handler import log_quota as log_ss_quota
from handler.redis_handler import redis_client
from handler.scan_handler import MetadataSource, ScanType, scan_platform
from handler.scan_operation_checkpoint import current_checkpoint_command
from logger.formatter import BLUE, LIGHTYELLOW
from logger.formatter import highlight as hl
from logger.logger import log
from models.rom import Rom
from utils import emoji

_OWNED_CONTENT_TIMEOUT = "owned_content_verification_timeout"


def _record_owned_content_timeout(platform, fs_rom, rom):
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


async def _identify_platform(
    platform_slug: str,
    scan_type: ScanType,
    fs_platforms: list[str],
    roms_ids: list[int],
    metadata_sources: list[str],
    launchbox_remote_enabled: bool,
    playmatch_enabled: bool,
    socket_manager: socketio.AsyncRedisManager,
    scan_stats: ScanStats,
    metadata_locale: str | None = None,
    metadata_only: bool = False,
    filesystem_scope_path: str | None = None,
) -> ScanStats:
    # Stop the scan if the flag is set
    if redis_client.get(STOP_SCAN_FLAG):
        raise ScanStoppedException()

    platform = db_platform_handler.get_platform_by_fs_slug(platform_slug)
    from handler.scan_folder_execution import current_folder_revisit

    if (
        platform
        and scan_type == ScanType.NEW_PLATFORMS
        and not current_folder_revisit()
    ):
        return scan_stats

    if current_folder_revisit():
        if platform is None:
            from handler.scan_operation_checkpoint import SourceEvidenceRejected

            raise SourceEvidenceRejected("inventory_refresh_required")
    else:
        scanned_platform = await scan_platform(platform_slug, fs_platforms)
        if platform:
            scanned_platform.id = platform.id
        await scan_stats.increment(
            socket_manager=socket_manager,
            scanned_platforms=1,
            new_platforms=1 if not platform else 0,
            identified_platforms=1 if scanned_platform.is_identified else 0,
        )
        platform = db_platform_handler.add_platform(scanned_platform)
    requested_rom_ids = set(roms_ids)
    from handler.scan_folder_execution import current_folder_snapshot

    folder_snapshot = current_folder_snapshot()

    from handler.scan_operation_worker import persist_active_platform

    persist_active_platform(platform)

    # Preparse the platform's gamelist.xml file and cache it
    if MetadataSource.GAMELIST in metadata_sources:
        await meta_gamelist_handler.populate_cache(platform)

    # Firmware reconciliation has platform-wide lifecycle effects. A
    # ROM-targeted operation must leave that unrelated inventory untouched.
    fs_firmware = []
    new_firmware = 0
    if not requested_rom_ids and folder_snapshot is None:
        try:
            fs_firmware = await fs_firmware_handler.get_firmware(platform.fs_slug)
        except FirmwareNotFoundException:
            fs_firmware = []

        if len(fs_firmware) == 0:
            log.warning(
                f"{hl(emoji.EMOJI_WARNING, color=LIGHTYELLOW)} No firmware found for {hl(platform.custom_name or platform.name, color=BLUE)}[{hl(platform.fs_slug)}]"
            )
        else:
            log.info(f"{hl(str(len(fs_firmware)))} firmware files found")

        for fs_fw in fs_firmware:
            new_firmware += await _identify_firmware(
                platform=platform,
                fs_fw=fs_fw,
            )

    # `new_firmware_count` is scoped to this scan: the client reports what the
    # scan discovered, not the platform's total firmware library.
    await socket_manager.emit(
        "scan:scanning_platform",
        {
            **PlatformSchema.model_validate(platform).model_dump(
                include={
                    "id",
                    "name",
                    "display_name",
                    "slug",
                    "fs_slug",
                    "is_identified",
                }
            ),
            "new_firmware_count": new_firmware,
        },
    )

    # This reduces the number of socket emissions
    await scan_stats.increment(
        socket_manager=socket_manager,
        scanned_firmware=len(fs_firmware),
        new_firmware=new_firmware,
    )

    if folder_snapshot is not None:
        from handler.scan_folder_execution import current_folder_entries

        fs_roms = current_folder_entries() or []
    else:
        try:
            fs_roms = await get_fs_rom_handler().get_roms(platform)
        except RomsNotFoundException as e:
            log.error(e)
            return scan_stats

    from handler.scan_collection_discovery import (
        filesystem_identity,
        identify_collection_game,
        selected_child_legacy_rom,
    )
    from handler.scan_mapping_identity_recovery import recover_mapping_identity
    from handler.scan_mapping_inventory import prepare_mapping_inventory

    fs_roms, mapping_inventory, fs_rom_names, missing_options = (
        prepare_mapping_inventory(
            platform,
            fs_roms,
            filesystem_scope_path,
            get_fs_rom_handler(),
            db_rom_handler,
        )
    )

    if len(fs_roms) == 0:
        log.warning(
            f"{hl(emoji.EMOJI_WARNING, color=LIGHTYELLOW)} No roms found, verify that the folder structure is correct"
        )
    else:
        log.info(f"{hl(str(len(fs_roms)))} roms found in the file system")

    # Snapshot the missing entries before the sync below clears the flag for any
    # whose file is back, so the skip path can still tell the client about them.
    previously_missing_rom_ids = db_rom_handler.get_missing_rom_ids(platform.id)

    from handler.scan_inventory_contracts import QuickScanDecision
    from handler.scan_inventory_status import emit_inventory_status
    from handler.windows_quick_execution import (
        WindowsQuickContext,
        bind_windows_quick,
        inspect_discovered_game,
    )

    quick_contexts: dict[int, WindowsQuickContext] = {}
    # Create semaphore to limit concurrent ROM scanning
    scan_semaphore = asyncio.Semaphore(SCAN_WORKERS)
    checkpoint_command = current_checkpoint_command()
    selected_scope = (
        dict(checkpoint_command.options).get("relative_path")
        if checkpoint_command is not None
        else None
    )
    if folder_snapshot is None and selected_scope and len(fs_roms) == 1:
        # A directly selected mapping child is already rooted at that child, so
        # get_roms() cannot infer the full mapping-relative path from its name.
        # Preserve it for legacy-identity recovery and the quick-inventory fence.
        fs_roms[0]["scan_relative_path"] = selected_scope
        fs_roms[0][
            "logical_fs_path"
        ] = get_fs_rom_handler().get_logical_roms_fs_structure(platform.fs_slug)

    async def scan_rom_with_semaphore(fs_rom: FSRom, rom: Rom | None) -> None:
        """Scan a single ROM with semaphore limiting"""
        from handler.filesystem.owned_content_proof import (
            OwnedContentProofRejected,
            owned_content_proof_timed_out,
        )

        async with scan_semaphore:
            from handler.scan_folder_write_guard import bind_folder_write_guard

            folder_guard = (
                bind_folder_write_guard(folder_snapshot, fs_rom)
                if folder_snapshot is not None
                else nullcontext()
            )
            with bind_windows_quick(quick_contexts.get(id(fs_rom))), folder_guard:
                try:
                    await identify_collection_game(
                        fs_rom,
                        _identify_rom,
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
                    _record_owned_content_timeout(platform, fs_rom, rom)
                    await scan_stats.increment(
                        socket_manager=socket_manager,
                        owned_content_proof_timeouts=1,
                    )
                    return
                quick = quick_contexts.get(id(fs_rom))
                if quick is not None and quick.binding is not None:
                    completed = db_rom_handler.get_rom(quick.binding.rom_id)
                    if completed is not None:
                        await emit_inventory_status(
                            socket_manager,
                            quick,
                            completed,
                            existing_game=rom is not None,
                        )

    for fs_roms_batch in batched(fs_roms, 200, strict=False):
        roms_by_fs_name = db_rom_handler.get_roms_by_fs_name(
            platform_id=platform.id,
            fs_names={fs_rom["fs_name"] for fs_rom in fs_roms_batch},
        )

        mapped_roms = (
            db_rom_handler.get_roms_by_filesystem_identity(
                platform.id,
                {
                    filesystem_identity(get_fs_rom_handler(), platform, entry)
                    for entry in fs_roms_batch
                },
            )
            if mapping_inventory
            else {}
        )

        # Separate skipped ROMs from those that need scanning
        skipped_rom_ids: list[int] = []
        restored_roms: list[Rom] = []
        roms_to_scan: list[tuple[FSRom, Rom | None]] = []

        for fs_rom in fs_roms_batch:
            fs_rom["mapping_nested_proof_state"] = (
                "unproven"
                if mapping_inventory and fs_rom["nested"]
                else "not_applicable"
            )
            rom = (
                mapped_roms.get(
                    filesystem_identity(get_fs_rom_handler(), platform, fs_rom)
                )
                if mapping_inventory
                else roms_by_fs_name.get(fs_rom["fs_name"])
            )
            legacy_rom = roms_by_fs_name.get(fs_rom["fs_name"])
            if folder_snapshot is not None:
                if requested_rom_ids and (
                    rom is None or rom.id not in requested_rom_ids
                ):
                    continue
                if (
                    rom is not None
                    and scan_type == ScanType.QUICK
                    and not metadata_only
                    and not requested_rom_ids
                    and platform.slug != "win"
                    and fs_rom.get("inventory_unchanged")
                    and not rom.missing_from_fs
                ):
                    from handler.scan_folder_write_guard import bind_folder_write_guard
                    from handler.scan_operation_checkpoint import record_checked_game

                    with bind_folder_write_guard(folder_snapshot, fs_rom):
                        record_checked_game(rom, outcome="skipped")
                    await scan_stats.increment(
                        socket_manager=socket_manager, scanned_roms=1
                    )
                else:
                    from handler.scan_folder_write_guard import bind_folder_write_guard
                    from handler.scan_operation_checkpoint import record_checked_game

                    with bind_folder_write_guard(folder_snapshot, fs_rom):
                        quick = await inspect_discovered_game(
                            platform,
                            fs_rom,
                            rom,
                            scan_type=scan_type.value,
                            rom_ids=roms_ids,
                            metadata_only=metadata_only,
                        )
                        if quick is not None:
                            quick_contexts[id(fs_rom)] = quick
                            if rom is not None:
                                await emit_inventory_status(
                                    socket_manager, quick, rom, existing_game=True
                                )
                            if rom is not None and quick.decision in {
                                QuickScanDecision.INCOMPLETE,
                                QuickScanDecision.REUSE,
                                QuickScanDecision.METADATA_ONLY,
                            }:
                                if rom.missing_from_fs:
                                    db_rom_handler.bulk_mark_present(
                                        platform.id, [rom.id]
                                    )
                                record_checked_game(
                                    rom,
                                    retry_pending=quick.decision
                                    in {
                                        QuickScanDecision.REUSE,
                                        QuickScanDecision.METADATA_ONLY,
                                    },
                                    outcome=(
                                        "warning"
                                        if quick.decision
                                        == QuickScanDecision.INCOMPLETE
                                        else "skipped"
                                    ),
                                )
                                await scan_stats.increment(
                                    socket_manager=socket_manager, scanned_roms=1
                                )
                                continue
                            if quick.decision == QuickScanDecision.INCOMPLETE:
                                quick_contexts.pop(id(fs_rom), None)
                    roms_to_scan.append((fs_rom, rom))
                continue
            # A ROM-targeted operation must not inspect, mark present, or
            # checkpoint unrelated filesystem entries. Keep a possible legacy
            # mapping candidate so a selected ROM can still be rebound below.
            if requested_rom_ids and not any(
                candidate is not None and candidate.id in requested_rom_ids
                for candidate in (rom, legacy_rom)
            ):
                continue
            rom, mapping_rebound = recover_mapping_identity(
                mapping_inventory,
                rom,
                legacy_rom,
                fs_rom,
                selected_child_legacy_rom,
            )
            if requested_rom_ids and (rom is None or rom.id not in requested_rom_ids):
                continue
            selected_legacy = selected_child_legacy_rom(rom, fs_rom)
            if selected_legacy is not None or mapping_rebound:
                # The catalog identity is still rooted at an old mapping. Do
                # not enlist it in the quick baseline until _identify_rom has
                # moved it under the selected mapping and rebuilt its files.
                quick = None
            else:
                quick = await inspect_discovered_game(
                    platform,
                    fs_rom,
                    rom,
                    scan_type=scan_type.value,
                    rom_ids=roms_ids,
                    metadata_only=metadata_only,
                )
            if quick is not None:
                quick_contexts[id(fs_rom)] = quick
                if rom is not None:
                    await emit_inventory_status(
                        socket_manager, quick, rom, existing_game=True
                    )
                if quick.decision == QuickScanDecision.INCOMPLETE:
                    # An inventory is a freshness optimization, not authority to
                    # discard a discovered PC game. Keep this ROM present and
                    # surface a per-game warning while later games continue.
                    if rom is None:
                        # New games have no prior manifest to refresh. Fall back
                        # to the ordinary discovery path, which does not read
                        # every byte on Windows, rather than treating a slow
                        # metadata walk as a failed game.
                        quick_contexts.pop(id(fs_rom), None)
                        roms_to_scan.append((fs_rom, rom))
                        continue
                    from handler.scan_operation_checkpoint import record_checked_game

                    log.warning(
                        "PC inventory incomplete for game %s: %s",
                        rom.fs_name,
                        quick.before.reason or "incomplete_evidence",
                    )
                    record_checked_game(rom, outcome="warning")
                    skipped_rom_ids.append(rom.id)
                    continue
                if quick.decision in {
                    QuickScanDecision.REUSE,
                    QuickScanDecision.METADATA_ONLY,
                }:
                    assert rom is not None
                    from handler.scan_operation_checkpoint import (
                        is_selected_collection_child,
                        record_completed_game,
                    )

                    if is_selected_collection_child(rom):
                        # Reused children do not enter _identify_rom, but an
                        # explicit child choice must still retire its parent.
                        record_completed_game(rom)
                    skipped_rom_ids.append(rom.id)
                    continue
            if (
                mapping_rebound
                or quick is not None
                or should_scan_rom(
                    scan_type=scan_type,
                    rom=rom,
                    roms_ids=roms_ids,
                    metadata_sources=metadata_sources,
                    fs_rom=fs_rom,
                )
            ):
                roms_to_scan.append((fs_rom, rom))
            elif rom:
                from handler.scan_pc_automation_observation import (
                    consider_scan_descriptions,
                )

                consider_scan_descriptions(rom)
                from handler.scan_operation_checkpoint import record_checked_game

                record_checked_game(rom, outcome="skipped")
                skipped_rom_ids.append(rom.id)
                if rom.id in previously_missing_rom_ids:
                    restored_roms.append(rom)

        # Bulk update all skipped ROMs in one query instead of per-ROM updates
        if skipped_rom_ids:
            db_rom_handler.bulk_mark_present(platform.id, skipped_rom_ids)
            await scan_stats.increment(
                socket_manager=socket_manager,
                scanned_roms=len(skipped_rom_ids),
            )

        # Skipped ROMs emit nothing, so a ROM whose file came back would keep its
        # stale "missing" badge in an open gallery until a refetch. Reload with
        # details since the scan-loop lookup only eager-loads the platform.
        for restored_rom in restored_roms:
            log.info(
                f"{hl(restored_rom.fs_name)} is back in the filesystem, "
                f"no longer {hl('missing', color=LIGHTYELLOW)}"
            )
            hydrated_rom = db_rom_handler.get_rom(restored_rom.id)
            if hydrated_rom is None:
                continue

            await _emit_scanning_rom(socket_manager, hydrated_rom)

        # Process only ROMs that actually need scanning
        scan_tasks = [
            scan_rom_with_semaphore(fs_rom=fs_rom, rom=rom)
            for fs_rom, rom in roms_to_scan
        ]

        if scan_tasks:
            batched_results = await asyncio.gather(*scan_tasks, return_exceptions=True)
            for result, (_fs_rom, _) in zip(
                batched_results, roms_to_scan, strict=False
            ):
                if isinstance(result, BaseException):
                    raise result
        quick_contexts.clear()

    missing_roms = (
        db_rom_handler.mark_missing_roms(platform.id, fs_rom_names, **missing_options)
        if folder_snapshot is None
        and not requested_rom_ids
        and filesystem_scope_path is None
        else []
    )
    if len(missing_roms) > 0:
        log.warning(f"{hl('Missing')} roms from filesystem:")
        for r in missing_roms:
            log.warning(f" - {r.fs_name}")

    missing_firmware = (
        db_firmware_handler.mark_missing_firmware(platform.id, fs_firmware)
        if not requested_rom_ids and folder_snapshot is None
        else []
    )
    if len(missing_firmware) > 0:
        log.warning(f"{hl('Missing')} firmware from filesystem:")
        for f in missing_firmware:
            log.warning(f" - {f}")

    if MetadataSource.SS in metadata_sources:
        log_ss_quota()

    return scan_stats
