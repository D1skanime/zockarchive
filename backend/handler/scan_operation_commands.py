"""Bind public scan choices to existing immutable mapped scan commands."""

import stat
from dataclasses import asdict

from endpoints.responses.scan_operations import ScanOperationRequest
from handler.database import db_platform_handler, db_rom_handler, db_storage_handler
from handler.filesystem.storage_policy import StorageOperation
from handler.scan_command import ScanScope, ScanTrigger
from handler.storage.read_context import MappingReadContext


def canonical_request(body: ScanOperationRequest) -> dict:
    payload = body.model_dump(exclude={"request_key"})
    if payload.get("collection_promotion") is None:
        payload.pop("collection_promotion", None)
    if not payload.get("folder_inventory_snapshots"):
        payload.pop("folder_inventory_snapshots", None)
    for key in ("platforms", "platform_fs_slugs", "roms_ids", "apis"):
        payload[key] = sorted(set(payload[key]))
    return payload


def normalize_scan_request(
    body: ScanOperationRequest, *, actor_id: int | None = None
) -> dict:
    from endpoints.sockets.scan import mapping_scan_commands
    from handler.scan_handler import MetadataSource, ScanType

    payload = canonical_request(body)
    if any(
        provider not in {source.value for source in MetadataSource}
        for provider in body.apis
    ):
        raise ValueError("unknown_metadata_provider")
    platforms = list(db_platform_handler.get_platforms())
    ids, slugs = set(body.platforms), set(body.platform_fs_slugs)
    if ids - {p.id for p in platforms} or slugs - {p.fs_slug for p in platforms}:
        raise ValueError("unknown_scan_platform")
    selected = [
        p
        for p in platforms
        if (p.id in ids if ids else not slugs or p.fs_slug in slugs)
    ]
    if set(body.filesystem_scope_paths) - {p.fs_slug for p in selected}:
        raise ValueError("scope_outside_selection")
    commands = mapping_scan_commands(
        payload["platforms"],
        trigger=ScanTrigger.MANUAL,
        scope=ScanScope.ROM if body.roms_ids else ScanScope.PLATFORM,
        scan_type=ScanType(body.type),
        platform_fs_slugs=payload["platform_fs_slugs"],
        filesystem_scope_paths=body.filesystem_scope_paths,
    )
    selected_roms = []
    source_mapping_ids: set[int] = set()
    for identity in body.roms_ids:
        rom = db_rom_handler.get_physical_rom(identity)
        if rom is None:
            raise ValueError("rom_outside_scan_scope")
        selected_roms.append(rom)
        source_mapping_ids.add(
            db_storage_handler.path_mapping(rom.platform_id, rom.full_path).id
        )
    if selected_roms:
        # A platform can own several roots. A ROM-targeted operation must run
        # only in the root that owns the persisted source, otherwise the
        # immutable checkpoint correctly rejects it as outside that mapping.
        commands = [
            command for command in commands if command.mapping_id in source_mapping_ids
        ]
    if not commands:
        raise ValueError("missing_scan_scope")
    if body.collection_promotion is not None:
        raise ValueError("collection_correction_unavailable")
    snapshots = body.folder_inventory_snapshots
    admitted_files: set[tuple[int, str]] = set()
    if snapshots:
        if body.type != "quick" or actor_id is None:
            raise ValueError("invalid_inventory_snapshot")
        if set(snapshots) - {str(command.mapping_id) for command in commands}:
            raise ValueError("invalid_inventory_snapshot")
        from handler.scan_folder_execution import inventory_scope_for_command
        from handler.scan_folder_publication import (
            admitted_folder_selection,
            validate_folder_snapshot,
        )

        for command in commands:
            snapshot = snapshots.get(str(command.mapping_id))
            if snapshot is not None:
                scope, selected_file = inventory_scope_for_command(command)
                validate_folder_snapshot(
                    command.mapping_id,
                    command.expected_revision,
                    actor_id,
                    snapshot.run_id,
                    snapshot.generation,
                    scope,
                )
                if selected_file:
                    admitted_folder_selection(
                        command.mapping_id,
                        command.expected_revision,
                        actor_id,
                        snapshot.run_id,
                        snapshot.generation,
                        selected_file,
                    )
                    admitted_files.add((command.mapping_id, selected_file))
    mapped_platforms = set()
    for command in commands:
        context = MappingReadContext(command.mapping_id, command.expected_revision)
        mapping = context.validate()
        mapped_platforms.add(mapping.platform_id)
        relative = dict(command.options).get("relative_path", "")
        if (command.mapping_id, relative) in admitted_files:
            with context.open(StorageOperation.STAT, relative) as source:
                if not stat.S_ISREG(source.stat().st_mode):
                    raise ValueError("inventory_refresh_required")
        else:
            with context.open(StorageOperation.RESOLVE, relative):
                pass
    expected_platforms = (
        {rom.platform_id for rom in selected_roms}
        if selected_roms
        else {platform.id for platform in selected}
    )
    if (ids or slugs) and mapped_platforms != expected_platforms:
        raise ValueError("mapping_not_ready")
    for rom in selected_roms:
        if rom.platform_id not in mapped_platforms:
            raise ValueError("rom_outside_scan_scope")
    from handler.scan_collection_policy import get_validated_promotion

    promotion = get_validated_promotion(body, commands)
    normalized = {
        "commands": [asdict(command) for command in commands],
        "request": payload,
    }
    if promotion is not None:
        normalized["collection_promotion"] = promotion
    return normalized
