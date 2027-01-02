from __future__ import annotations

import asyncio
import stat

import socketio  # type: ignore
from sqlalchemy.exc import IntegrityError

from config.config_manager import config_manager as cm
from endpoints.sockets.scan_decisions import _should_get_rom_files
from endpoints.sockets.scan_media import _emit_scanning_rom
from endpoints.sockets.scan_rom_identification_media import publish_identified_rom_media
from endpoints.sockets.scan_runtime import STOP_SCAN_FLAG, ScanStats
from exceptions.storage_exceptions import StorageResolutionError
from handler.database import db_download_manifest_handler, db_rom_handler
from handler.database.catalog_lifecycle_handler import CatalogLifecycleHandler
from handler.database.download_source_evidence_preparation import (
    prepare_scanned_source_evidence,
)
from handler.database.rom_source_identity_handler import (
    SourceDirectoryIdentity,
    persist_completed_identity,
)
from handler.database.scan_write_fence import require_scan_write_context
from handler.filesystem import fs_resource_handler, get_fs_rom_handler
from handler.filesystem.roms_handler import FSRom
from handler.filesystem.scan_media_publication import ScanMediaBatch, merge_scan_rom
from handler.filesystem.storage_policy import StorageOperation
from handler.metadata.rom_media import retain_igdb_media
from handler.redis_handler import redis_client
from handler.scan_collection_discovery import prepare_selected_legacy_child
from handler.scan_handler import (
    ScanType,
    persist_soundtrack_cover,
    scan_rom,
)
from handler.scan_identification_completion import (
    bind_identification_completion,
    protect_identification_completion,
)
from handler.scan_metadata_result import transfer_scan_decision_attribution
from handler.scan_nonfolder_guard import guard_identification
from handler.scan_operation_checkpoint import current_checkpoint_command
from handler.storage.read_context import MappingReadContext
from logger.formatter import BLUE
from logger.formatter import highlight as hl
from logger.logger import log
from models.platform import Platform
from models.rom import Rom

catalog_lifecycle_handler = CatalogLifecycleHandler()


def _completed_source_directory_identity(
    fs_rom: FSRom,
) -> SourceDirectoryIdentity | None:
    """Accept a completed mapped directory fact only after a final STAT check."""
    if (
        not fs_rom["nested"]
        or fs_rom.get("mapping_nested_proof_state") == "not_applicable"
    ):
        return None
    fact = fs_rom.get("source_directory_identity")
    command = current_checkpoint_command()
    if not isinstance(fact, dict) or command is None:
        return None
    context = MappingReadContext(command.mapping_id, command.expected_revision)
    try:
        mapping = context.validate()
    except StorageResolutionError:
        return None
    if fact.get("storage_root_id") != mapping.storage_root_id:
        return None
    try:
        identity = SourceDirectoryIdentity(
            storage_root_id=fact["storage_root_id"],
            device=fact["device"],
            inode=fact["inode"],
        )
    except (KeyError, ValueError):
        return None
    relative_path = fs_rom.get("scan_relative_path", fs_rom["fs_name"])
    try:
        with context.open(StorageOperation.STAT, relative_path) as source:
            metadata = source.stat()
        context.boundary()
    except StorageResolutionError:
        return None
    if not stat.S_ISDIR(metadata.st_mode):
        return None
    if (metadata.st_dev, metadata.st_ino) != (identity.device, identity.inode):
        return None
    return identity


@guard_identification
@protect_identification_completion
async def _identify_rom(
    platform: Platform,
    fs_rom: FSRom,
    rom: Rom | None,
    scan_type: ScanType,
    roms_ids: list[int],
    metadata_sources: list[str],
    launchbox_remote_enabled: bool,
    playmatch_enabled: bool,
    socket_manager: socketio.AsyncRedisManager,
    scan_stats: ScanStats,
    metadata_locale: str | None = None,
    metadata_only: bool = False,
) -> None:
    require_scan_write_context()
    from handler.scan_operation_worker import check_worker_boundary

    check_worker_boundary()
    # Break early if the flag is set
    if redis_client.get(STOP_SCAN_FLAG):
        return

    # Update properties that don't require metadata
    parsed_tags = get_fs_rom_handler().parse_tags(fs_rom["fs_name"])
    roms_path = fs_rom.get(
        "logical_fs_path",
        get_fs_rom_handler().get_logical_roms_fs_structure(platform.fs_slug),
    )

    rom_attrs = {
        "fs_name": fs_rom["fs_name"],
        "fs_path": roms_path,
        "regions": parsed_tags.regions,
        "revision": parsed_tags.revision,
        "version": parsed_tags.version,
        "languages": parsed_tags.languages,
        "tags": parsed_tags.other_tags,
        "platform_id": platform.id,
        "name": get_fs_rom_handler().get_file_name_with_no_tags(fs_rom["fs_name"]),
        "url_cover": "",
        "url_manual": "",
        "url_screenshots": [],
    }
    selected_legacy_child = prepare_selected_legacy_child(rom, fs_rom, roms_path)
    calculate_hashes = not cm.get_config().SKIP_HASH_CALCULATION
    from handler.windows_quick_execution import (
        current_windows_quick,
        inventory_binding,
        prepare_quick_refresh,
        reconcile_quick_files,
    )

    quick = current_windows_quick()
    if quick is not None:
        candidate = rom if rom is not None else Rom(**rom_attrs, platform=platform)
        quick_handler = quick.handler or get_fs_rom_handler()
        await prepare_quick_refresh(
            quick, quick_handler, candidate, calculate_hashes=calculate_hashes
        )

    newly_added: bool = rom is None
    reassociated: bool = False
    files_built: bool = False
    mapping_nested_unproven = fs_rom.get("mapping_nested_proof_state") == "unproven"

    if rom is None:
        # No entry matches this filename. Before treating it as new, hash
        # the files and check whether they belong to an existing entry that went
        # missing (a renamed or moved ROM), so its collections, notes, and
        # uploaded assets carry over instead of being orphaned on a duplicate.
        if not mapping_nested_unproven:
            parsed_rom_files = (
                quick.files
                if quick is not None
                else await get_fs_rom_handler().get_rom_files(
                    Rom(**rom_attrs, platform=platform),
                    calculate_hashes=calculate_hashes,
                    grouped_source_files=fs_rom.get("grouped_source_files"),
                )
            )
            fs_rom.update(
                {
                    "files": parsed_rom_files.rom_files,
                    "crc_hash": parsed_rom_files.crc_hash,
                    "md5_hash": parsed_rom_files.md5_hash,
                    "sha1_hash": parsed_rom_files.sha1_hash,
                    "ra_hash": parsed_rom_files.ra_hash,
                }
            )
            files_built = True

            from handler.scan_folder_execution import current_folder_snapshot

            missing_match = (
                db_rom_handler.get_matching_missing_rom(
                    platform_id=platform.id,
                    logical_path=f"{roms_path}/{fs_rom['fs_name']}",
                    crc_hash=parsed_rom_files.crc_hash,
                    md5_hash=parsed_rom_files.md5_hash,
                    sha1_hash=parsed_rom_files.sha1_hash,
                )
                if current_folder_snapshot() is None
                else None
            )
            if missing_match is not None:
                # Move the existing entry onto the new file, clearing its missing state.
                from handler.scan_catalog_evidence import (
                    related_scan_sources,
                    rom_values,
                )

                with related_scan_sources(
                    [missing_match.id],
                    expected_values={missing_match.id: rom_values(missing_match)},
                ):
                    rom = db_rom_handler.update_rom(
                        missing_match.id,
                        {
                            "fs_name": fs_rom["fs_name"],
                            "fs_path": roms_path,
                            "regions": parsed_tags.regions,
                            "revision": parsed_tags.revision,
                            "version": parsed_tags.version,
                            "languages": parsed_tags.languages,
                            "tags": parsed_tags.other_tags,
                            "missing_from_fs": False,
                        },
                    )
                reassociated = True
                newly_added = False
                log.info(
                    f"Reassociated {hl(fs_rom['fs_name'])} with existing entry "
                    f"{hl(rom.name or rom.fs_name, color=BLUE)} by file hash"
                )
        if rom is None:
            try:
                rom = db_rom_handler.add_rom(Rom(**rom_attrs))
            except IntegrityError:
                # A concurrent scan already created this ROM, so skip it here.
                log.debug(
                    f"Skipping {hl(fs_rom['fs_name'])}: already created by a concurrent scan"
                )
                return

    # Build rom files object before scanning. A reassociated ROM always rebuilds
    # its files so the stale paths from the old filename are replaced.
    should_update_files = not metadata_only and (
        quick is not None
        or reassociated
        or selected_legacy_child
        # A grouped disc set is represented by one catalog ROM and needs both
        # physical archives reconciled even when its Disc 1 row already exists.
        or bool(fs_rom.get("grouped_source_files"))
        or bool(fs_rom.get("folder_missing_files"))
        or _should_get_rom_files(
            scan_type=scan_type,
            rom=rom,
            newly_added=newly_added,
            roms_ids=roms_ids,
            fs_rom=fs_rom,
        )
    )
    if should_update_files and not files_built:
        # Get hash calculation setting from config
        if calculate_hashes:
            log.debug(f"Calculating file hashes for {rom.fs_name}...")

        parsed_rom_files = (
            quick.files
            if quick is not None
            else await get_fs_rom_handler().get_rom_files(
                rom,
                calculate_hashes=calculate_hashes,
                grouped_source_files=fs_rom.get("grouped_source_files"),
            )
        )
        fs_rom.update(
            {
                "files": parsed_rom_files.rom_files,
                "crc_hash": parsed_rom_files.crc_hash,
                "md5_hash": parsed_rom_files.md5_hash,
                "sha1_hash": parsed_rom_files.sha1_hash,
                "ra_hash": parsed_rom_files.ra_hash,
            }
        )

    log.debug(f"Scanning {rom.fs_name}...")
    scanned_rom = await scan_rom(
        scan_type=scan_type,
        platform=platform,
        rom=rom,
        fs_rom=fs_rom,
        metadata_sources=metadata_sources,
        newly_added=newly_added,
        launchbox_remote_enabled=launchbox_remote_enabled,
        playmatch_enabled=playmatch_enabled,
        metadata_locale=metadata_locale,
        metadata_only=metadata_only,
        socket_manager=socket_manager,
    )

    # `scan_rom` has normalized the IGDB response but it is still transient here.
    # Retain its role and native-ID inventory on the row that merge_scan_rom writes.
    if scanned_rom.igdb_id and isinstance(scanned_rom.igdb_metadata, dict):
        retain_igdb_media({"igdb_metadata": scanned_rom.igdb_metadata}, scanned_rom)

    await scan_stats.increment(
        socket_manager=socket_manager,
        scanned_roms=1,
        new_roms=1 if newly_added else 0,
        identified_roms=1 if scanned_rom.is_identified else 0,
    )

    _added_rom = merge_scan_rom(scanned_rom)
    # add_rom returns a separately loaded ORM instance; transient scan facts
    # must accompany that instance into the canonical completion checkpoint.
    transfer_scan_decision_attribution(scanned_rom, _added_rom)
    _added_rom._folder_scan_newly_added = newly_added
    if not mapping_nested_unproven:
        catalog_lifecycle_handler.reconnect_retained_identity(
            rom_id=_added_rom.id,
            platform_id=platform.id,
            logical_path=f"{roms_path}/{fs_rom['fs_name']}",
            crc_hash=fs_rom["crc_hash"],
            md5_hash=fs_rom["md5_hash"],
            sha1_hash=fs_rom["sha1_hash"],
        )

    if _added_rom.is_identified:
        await _emit_scanning_rom(socket_manager, _added_rom)

    if quick is not None and quick.binding is None:
        quick.binding = inventory_binding(
            _added_rom, fs_rom.get("scan_relative_path", _added_rom.fs_name)
        )

    if should_update_files:
        # Reconcile against the existing rows instead of replacing them, so file
        # ids survive a rescan and anything keyed on them (track metadata,
        # persisted soundtrack covers) stays valid.
        with ScanMediaBatch(
            _added_rom.id, _added_rom.platform_id, fs_resource_handler.storage
        ) as unit:
            if quick is not None:
                quick_handler = quick.handler or get_fs_rom_handler()
                synced, synced_components = unit.publish_and_associate(
                    lambda session: reconcile_quick_files(
                        quick, quick_handler, _added_rom, session
                    )
                )
                quick.files_reconciled = True
                quick.components_reconciled = True
                bind_identification_completion(_added_rom)
                from handler.scan_handler import auto_link_pc_dlc_components

                auto_link_pc_dlc_components(rom, synced_components)
                await asyncio.to_thread(
                    prepare_scanned_source_evidence,
                    db_download_manifest_handler,
                    _added_rom.id,
                )
            else:
                synced = unit.publish_and_associate(
                    lambda session: db_rom_handler.sync_rom_files(
                        _added_rom.id, fs_rom["files"], session=session
                    )
                )
                bind_identification_completion(_added_rom)
        for saved in synced.files:
            persist_soundtrack_cover(saved, _added_rom)
    else:
        bind_identification_completion(_added_rom)

    await publish_identified_rom_media(
        platform=platform,
        scanned_rom=scanned_rom,
        catalog_rom=_added_rom,
        previous_rom=rom,
        scan_type=scan_type,
        metadata_sources=metadata_sources,
        metadata_only=metadata_only,
        newly_added=newly_added,
        socket_manager=socket_manager,
        scan_stats=scan_stats,
    )
    if getattr(scanned_rom, "_initialize_owned_media_on_first_identity", False):
        # Publication is complete, so initialization consumes only the durable
        # owned catalog and cannot cause a second provider request.
        db_rom_handler.initialize_owned_media_selection(_added_rom.id)
    identity = _completed_source_directory_identity(fs_rom)
    if identity is not None:
        outcome = persist_completed_identity(_added_rom.id, identity)
        if outcome.state == "ambiguous_or_absent":
            log.warning(
                "Directory identity was not persisted for ROM %s", _added_rom.id
            )
