"""Storage-capability execution for an immutable mapping scan revision."""

from __future__ import annotations

import asyncio
from typing import Any

from handler.database.scan_write_fence import require_scan_write_context
from handler.filesystem import fs_rom_handler, use_fs_rom_handler
from handler.filesystem.storage_policy import StorageOperation
from handler.scan_types import MappedScanCommand
from handler.storage.read_context import MappingReadContext


async def execute_mapped_scan(command: MappedScanCommand, scan_batch: Any) -> Any:
    """Run one mapping revision inside its storage and write-fence boundaries."""
    require_scan_write_context()
    context = MappingReadContext(command.mapping_id, command.expected_revision)
    with context.open(StorageOperation.SCAN, first_use_operation="scan") as capability:
        from handler.scan_folder_execution import current_folder_snapshot

        entries = [] if current_folder_snapshot() is not None else capability.scan()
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
