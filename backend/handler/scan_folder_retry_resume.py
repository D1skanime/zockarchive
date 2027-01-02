"""Restore queued retry decisions after a fenced scan worker restart."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.scan_operation_checkpoint import (
    SourceEvidenceRejected,
    bind_checkpoint_command,
)
from models.scan_operation import ScanOperationItem


def completed_retry_owner(operation_id, snapshot, path, rom):
    """Bind retry ownership to this operation's durable game result."""
    with sync_session() as session:
        items = session.scalars(
            select(ScanOperationItem).where(
                ScanOperationItem.operation_id == operation_id,
                ScanOperationItem.mapping_id == snapshot.mapping_id,
                ScanOperationItem.expected_revision == snapshot.revision,
                ScanOperationItem.relative_path == path,
                ScanOperationItem.provider == "",
                ScanOperationItem.outcome.in_(("completed", "skipped", "warning")),
            )
        )
        return any(
            item.checkpoint.get("game_result") is True
            and item.checkpoint.get("rom_id") == rom.id
            and item.checkpoint.get("rom_incarnation") == rom.incarnation_token
            for item in items
        )


def _retry_page(operation_id, after):
    with sync_session() as session:
        rows = list(
            session.scalars(
                select(ScanOperationItem)
                .where(
                    ScanOperationItem.operation_id == operation_id,
                    ScanOperationItem.provider == "",
                    ScanOperationItem.id > after,
                )
                .order_by(ScanOperationItem.id)
                .limit(256)
            )
        )
        return [
            (
                row.id,
                row.mapping_id,
                row.relative_path,
                row.checkpoint.get("rom_id"),
                row.checkpoint.get("rom_incarnation"),
                bool(row.checkpoint.get("retry_pending")),
            )
            for row in rows
        ]


async def restore_folder_retry_work(operation_id, commands, snapshots, coordinator):
    from handler.database import db_platform_handler, db_rom_handler
    from handler.filesystem import use_fs_rom_handler
    from handler.filesystem.roms_handler import FSRomsHandler
    from handler.scan_folder_candidates import snapshot_entry_for_path
    from handler.scan_folder_execution import bind_folder_snapshot
    from handler.scan_folder_write_guard import (
        bind_folder_write_guard,
        check_folder_write,
    )
    from handler.scan_pc_automation_observation import consider_scan_descriptions
    from handler.storage.read_context import MappingReadContext
    from handler.windows_quick_execution import inspect_discovered_game

    by_mapping = {command.mapping_id: command for command in commands}
    after = 0
    while True:
        rows = _retry_page(operation_id, after)
        if not rows:
            break
        for identity, mapping_id, path, rom_id, incarnation, pending in rows:
            after = identity
            if not pending or any(
                work.rom_id == rom_id for work in coordinator.work.values()
            ):
                continue
            snapshot = snapshots.get(mapping_id)
            command = by_mapping.get(mapping_id)
            rom = db_rom_handler.get_physical_rom(rom_id) if rom_id else None
            if snapshot is None or command is None or rom is None:
                raise SourceEvidenceRejected("inventory_refresh_required")
            if not incarnation or rom.incarnation_token != incarnation:
                raise SourceEvidenceRejected("inventory_conflict_unresolved")
            entry = snapshot_entry_for_path(snapshot, path)
            if entry.get("inventory_existing_rom_id") != rom_id:
                raise SourceEvidenceRejected("inventory_conflict_unresolved")
            mapping = MappingReadContext(mapping_id, snapshot.revision).validate()
            platform = db_platform_handler.get_platform(rom.platform_id)
            if platform is None:
                raise SourceEvidenceRejected("inventory_refresh_required")
            with (
                bind_checkpoint_command(command),
                bind_folder_snapshot(snapshot, [entry]),
                bind_folder_write_guard(snapshot, entry, rom),
                use_fs_rom_handler(FSRomsHandler.for_mapping(mapping, path)),
            ):
                with sync_session() as session:
                    from handler.database.scan_write_fence import (
                        configure_owned_scan_session,
                    )

                    configure_owned_scan_session(session)
                    check_folder_write(session)
                if platform.slug == "win" and entry.get("nested"):
                    await inspect_discovered_game(
                        platform,
                        entry,
                        rom,
                        scan_type="quick",
                        rom_ids=[],
                        metadata_only=False,
                    )
                else:
                    consider_scan_descriptions(rom)
