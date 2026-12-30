"""Reuse fenced completed game results while resuming an interrupted batch."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.scan_folder_write_guard import bind_folder_write_guard, check_folder_write
from handler.scan_operation_checkpoint import SourceEvidenceRejected
from models.scan_operation import ScanOperationItem


def remaining_folder_entries(operation_id, snapshot, entries):
    paths = [entry["scan_relative_path"] for entry in entries]
    if not paths:
        return entries, {"scanned_roms": 0, "new_roms": 0, "identified_roms": 0}
    with sync_session() as session:
        rows = session.scalars(
            select(ScanOperationItem).where(
                ScanOperationItem.operation_id == operation_id,
                ScanOperationItem.mapping_id == snapshot.mapping_id,
                ScanOperationItem.expected_revision == snapshot.revision,
                ScanOperationItem.relative_path.in_(paths),
                ScanOperationItem.provider == "",
                ScanOperationItem.outcome.in_(("completed", "skipped")),
            )
        )
        completed = {
            row.relative_path: row for row in rows if row.checkpoint.get("game_result")
        }
        remaining = []
        counts = {"scanned_roms": 0, "new_roms": 0, "identified_roms": 0}
        for entry in entries:
            result = completed.get(entry["scan_relative_path"])
            previous_id = result.checkpoint.get("rom_id") if result else None
            if previous_id is None or previous_id != entry.get(
                "inventory_existing_rom_id"
            ):
                remaining.append(entry)
                continue
            assert result is not None
            # A completed result is reusable only if the same source still has
            # the same owner and passes the current publication fence.
            with bind_folder_write_guard(snapshot, entry):
                check_folder_write(session)
            counts["scanned_roms"] += 1
            if result.outcome == "completed":
                scan_counts = result.checkpoint.get("scan_counts")
                if isinstance(scan_counts, dict):
                    allowed = {
                        "scanned_roms",
                        "new_roms",
                        "identified_roms",
                        "provider_media_added",
                        "provider_media_present",
                        "provider_media_suppressed",
                        "provider_media_duplicate",
                        "provider_media_missing_association",
                        "provider_media_provider_failure",
                    }
                    if (
                        set(scan_counts) - allowed
                        or scan_counts.get("scanned_roms") != 1
                        or any(
                            type(v) is not int or v < 0 for v in scan_counts.values()
                        )
                    ):
                        raise SourceEvidenceRejected(
                            "inventory_resume_counters_unavailable"
                        )
                    counts["scanned_roms"] -= 1
                    for field, value in scan_counts.items():
                        counts[field] = counts.get(field, 0) + value
                    continue
                if not isinstance(
                    result.checkpoint.get("newly_added"), bool
                ) or not isinstance(result.checkpoint.get("metadata_identified"), bool):
                    raise SourceEvidenceRejected(
                        "inventory_resume_counters_unavailable"
                    )
                counts["new_roms"] += int(result.checkpoint["newly_added"])
                counts["identified_roms"] += int(
                    bool(result.checkpoint.get("metadata_identified"))
                )
        return remaining, counts
