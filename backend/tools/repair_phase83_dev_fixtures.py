"""Remove only the four human-approved legacy Phase 83 Dev fixture ROMs.

This explicit maintenance tool is never called by normal startup. It first
prints a minimal inventory. ``--apply`` refuses any identity mismatch and uses
the repository ROM deletion handler so ORM/database cascades retain integrity.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import text

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from handler.database import db_rom_handler  # noqa: E402
from handler.database.base_handler import sync_session  # noqa: E402

EXPECTED = {
    7070: "KI57ce Rename Baseline BCES00065",
    7072: "KI57ce Rename After Catalog Delete BCES00065",
    7073: "ZA-UAT-Download-Gruppen",
    7074: "ZA-UAT-Queue-Zweitspiel",
}


def inventory() -> list[dict[str, object]]:
    records = []
    for rom_id, expected_name in EXPECTED.items():
        rom = db_rom_handler.get_rom_simple(rom_id)
        records.append(
            {
                "id": rom_id,
                "expected_name": expected_name,
                "found": rom is not None,
                "name": rom.name if rom is not None else None,
                "fs_name": rom.fs_name if rom is not None else None,
            }
        )
    return records


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    records = inventory()
    print(json.dumps(records, sort_keys=True))
    if not args.apply:
        return 0
    mismatches = [
        item
        for item in records
        if item["found"] and item["fs_name"] != item["expected_name"]
    ]
    if mismatches:
        raise RuntimeError("refusing to delete a non-approved fixture identity")
    with sync_session.begin() as session:
        for item in records:
            if not item["found"]:
                continue
            rom_id = int(item["id"])
            session.execute(
                text(
                    "DELETE archive_entry FROM download_manifest_archive_entries "
                    "AS archive_entry JOIN download_manifest_members AS member "
                    "ON archive_entry.download_manifest_member_id = member.id "
                    "JOIN download_manifest_components AS component "
                    "ON member.download_manifest_component_id = component.id "
                    "JOIN download_manifests AS manifest "
                    "ON component.manifest_id = manifest.id "
                    "WHERE manifest.rom_id = :rom_id"
                ),
                {"rom_id": rom_id},
            )
            session.execute(
                text(
                    "DELETE entry FROM download_order_entries AS entry "
                    "JOIN download_manifest_plan_entries AS plan "
                    "ON entry.plan_entry_id = plan.id "
                    "JOIN download_manifest_members AS member "
                    "ON plan.manifest_member_id = member.id "
                    "JOIN download_manifest_components AS component "
                    "ON member.download_manifest_component_id = component.id "
                    "JOIN download_manifests AS manifest "
                    "ON component.manifest_id = manifest.id "
                    "WHERE manifest.rom_id = :rom_id"
                ),
                {"rom_id": rom_id},
            )
            session.execute(
                text(
                    "DELETE plan FROM download_manifest_plan_entries AS plan "
                    "JOIN download_manifest_members AS member "
                    "ON plan.manifest_member_id = member.id "
                    "JOIN download_manifest_components AS component "
                    "ON member.download_manifest_component_id = component.id "
                    "JOIN download_manifests AS manifest "
                    "ON component.manifest_id = manifest.id "
                    "WHERE manifest.rom_id = :rom_id"
                ),
                {"rom_id": rom_id},
            )
            session.execute(
                text(
                    "DELETE member FROM download_manifest_members AS member "
                    "JOIN download_manifest_components AS component "
                    "ON member.download_manifest_component_id = component.id "
                    "JOIN download_manifests AS manifest "
                    "ON component.manifest_id = manifest.id "
                    "WHERE manifest.rom_id = :rom_id"
                ),
                {"rom_id": rom_id},
            )
            session.execute(
                text(
                    "DELETE source_version FROM download_source_versions "
                    "AS source_version JOIN rom_component_manifest_members AS member "
                    "ON source_version.manifest_member_id = member.id "
                    "JOIN rom_components AS component ON member.component_id = component.id "
                    "WHERE component.rom_id = :rom_id"
                ),
                {"rom_id": rom_id},
            )
            db_rom_handler.delete_rom(rom_id, session=session)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
