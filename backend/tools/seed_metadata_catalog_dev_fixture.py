"""Prepare the bounded developer fixture used by metadata catalog Root UAT.

This tool is intentionally separate from application startup and migrations.
It only copies tracked, tiny simulation files to an explicit developer target,
then verifies the two existing catalog identities in the local database.  It
never contacts a provider, changes manual metadata, or writes a ROM identity.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from sqlalchemy import select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from handler.database.base_handler import sync_session  # noqa: E402
from models.rom import Rom  # noqa: E402
from models.rom._component import RomComponent, RomComponentMetadata  # noqa: E402

FIXTURE_SOURCE = BACKEND_ROOT / "romm_test" / "metadata_catalog_dev"
GAME_STEAM_ID = 1_091_500
DLC_STEAM_ID = 2_138_330
REQUIRED_FILES = (
    Path("win/roms/Cyberpunk 2077/base/Cyberpunk2077.fixture"),
    Path("win/roms/Cyberpunk 2077/DLC/Phantom Liberty/PhantomLiberty.fixture"),
)


def _copy_files(destination: Path) -> None:
    """Copy only known tiny fixture files, refusing to replace differing data."""
    for relative_path in REQUIRED_FILES:
        source = FIXTURE_SOURCE / relative_path
        target = destination / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if target.read_bytes() != source.read_bytes():
                raise RuntimeError(
                    f"refusing to overwrite non-fixture file: {relative_path}"
                )
            continue
        shutil.copyfile(source, target)


def _inventory() -> dict[str, object]:
    """Read only the stable IDs needed by the catalog fixture contract."""
    with sync_session.begin() as session:
        rom = session.scalar(select(Rom).where(Rom.steam_id == GAME_STEAM_ID))
        if rom is None:
            return {"game_present": False, "dlc_present": False}
        dlc = session.scalar(
            select(RomComponent)
            .join(RomComponentMetadata)
            .where(
                RomComponent.rom_id == rom.id,
                RomComponentMetadata.steam_id == DLC_STEAM_ID,
            )
        )
        return {
            "game_present": True,
            "dlc_present": dlc is not None,
            "rom_id": rom.id,
            "component_id": dlc.id if dlc is not None else None,
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--target",
        type=Path,
        help="explicit developer library target for the tracked simulation files",
    )
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.apply:
        if args.target is None:
            parser.error("--apply requires --target")
        _copy_files(args.target.resolve())
    result = _inventory()
    result["fixture_files_present"] = all(
        (FIXTURE_SOURCE / path).is_file() for path in REQUIRED_FILES
    )
    result["files_copied"] = bool(args.apply)
    print(json.dumps(result, sort_keys=True))
    if not result["game_present"] or not result["dlc_present"]:
        raise RuntimeError("catalog Dev seed identities are missing after bootstrap")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
