"""Reuse fenced completed game results while resuming an interrupted batch."""

from contextlib import ExitStack

from sqlalchemy import select

from decorators.database import begin_session
from handler.database.base_handler import sync_session
from handler.scan_folder_write_guard import (
    bind_folder_write_guard,
    prepare_folder_write_scope,
)
from handler.scan_inventory_contracts import QuickScanDecision
from handler.scan_operation_checkpoint import SourceEvidenceRejected
from models.rom import Rom, RomFile
from models.scan_operation import ScanOperationItem


@begin_session
def get_rom_ids_with_files(ids, *, session=None):
    return set(
        session.scalars(
            select(RomFile.rom_id).where(RomFile.rom_id.in_(ids)).distinct()
        )
    )


def mark_missing_folder_files(entries):
    """Keep directory games with no saved files eligible for reconciliation."""
    ids = {
        entry["inventory_existing_rom_id"]
        for entry in entries
        if entry.get("nested") and entry.get("inventory_existing_rom_id") is not None
    }
    if not ids:
        return
    present = get_rom_ids_with_files(ids)
    for entry in entries:
        if (
            entry.get("nested")
            and entry.get("inventory_existing_rom_id") in ids - present
        ):
            entry["folder_missing_files"] = True
            entry["inventory_unchanged"] = False


def folder_quick_reusable(quick, entry, metadata_only):
    decision = quick.decision
    if decision == QuickScanDecision.INCOMPLETE:
        return True
    return decision in {QuickScanDecision.REUSE, QuickScanDecision.METADATA_ONLY} and (
        metadata_only or not entry.get("folder_missing_files")
    )


def remaining_folder_entries(operation_id, snapshot, entries):
    paths = [entry["scan_relative_path"] for entry in entries]
    if not paths:
        return entries, {"scanned_roms": 0, "new_roms": 0, "identified_roms": 0}
    with sync_session() as session:
        if session.get_bind().dialect.name in {"postgresql", "mysql", "mariadb"}:
            session.connection(execution_options={"isolation_level": "READ COMMITTED"})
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
        reusable = []
        for entry in entries:
            result = completed.get(entry["scan_relative_path"])
            previous_id = result.checkpoint.get("rom_id") if result else None
            if (
                entry.get("folder_missing_files")
                or previous_id is None
                or previous_id != entry.get("inventory_existing_rom_id")
            ):
                remaining.append(entry)
                continue
            assert result is not None
            rom = session.get(Rom, previous_id)
            if (
                rom is None
                or not result.checkpoint.get("rom_incarnation")
                or (rom.incarnation_token != result.checkpoint["rom_incarnation"])
            ):
                raise SourceEvidenceRejected("inventory_conflict_unresolved")
            reusable.append((entry, result, rom))

        with ExitStack() as stack:
            guards = [
                stack.enter_context(bind_folder_write_guard(snapshot, entry, rom))
                for entry, _, rom in reusable
            ]
            if guards:
                prepare_folder_write_scope(session, batch=guards)

        for _entry, result, _rom in reusable:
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
