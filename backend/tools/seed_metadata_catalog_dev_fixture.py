"""Prepare the bounded developer fixture used by metadata catalog Root UAT.

This tool is intentionally separate from application startup and migrations.
It copies tracked, tiny simulation files to an explicit developer target, then
ensures the two bounded catalog identities exist in a Dev database. It never
contacts a provider or changes existing manual metadata.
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
from models.platform import Platform  # noqa: E402
from models.rom import Rom  # noqa: E402
from models.rom._component import (  # noqa: E402
    RomComponent,
    RomComponentMetadata,
)
from models.rom._file import RomFile  # noqa: E402
from models.rom._shared import RomComponentKind  # noqa: E402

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


def _ensure_seed() -> dict[str, object]:
    """Create only absent Dev rows, preserving all pre-existing local values."""
    with sync_session.begin() as session:
        platform = session.scalar(select(Platform).where(Platform.fs_slug == "win"))
        if platform is None:
            platform = Platform(slug="win", fs_slug="win", name="Windows")
            session.add(platform)
            session.flush()
        rom = session.scalar(select(Rom).where(Rom.steam_id == GAME_STEAM_ID))
        game_created = rom is None
        if rom is None:
            rom = Rom(
                platform_id=platform.id,
                steam_id=GAME_STEAM_ID,
                fs_name="Cyberpunk 2077",
                fs_name_no_tags="Cyberpunk 2077",
                fs_name_no_ext="Cyberpunk 2077",
                fs_extension="",
                fs_path="Cyberpunk 2077",
                name="Cyberpunk 2077",
            )
            session.add(rom)
            session.flush()
            session.add(
                RomFile(
                    rom_id=rom.id,
                    file_name="Cyberpunk2077.fixture",
                    file_path="Cyberpunk 2077/base",
                    file_size_bytes=(FIXTURE_SOURCE / REQUIRED_FILES[0]).stat().st_size,
                )
            )
            session.add(
                RomComponent(
                    rom_id=rom.id,
                    relative_path="base",
                    kind=RomComponentKind.BASE,
                )
            )
        dlc = session.scalar(
            select(RomComponent)
            .join(RomComponentMetadata)
            .where(
                RomComponent.rom_id == rom.id,
                RomComponentMetadata.steam_id == DLC_STEAM_ID,
            )
        )
        dlc_created = dlc is None
        if dlc is None:
            dlc = RomComponent(
                rom_id=rom.id,
                relative_path="DLC/Phantom Liberty",
                kind=RomComponentKind.DLC,
            )
            session.add(dlc)
            session.flush()
            session.add(
                RomComponentMetadata(
                    component_id=dlc.id,
                    steam_id=DLC_STEAM_ID,
                    name="Cyberpunk 2077: Phantom Liberty",
                )
            )
        return {
            "game_present": True,
            "dlc_present": True,
            "rom_id": rom.id,
            "component_id": dlc.id,
            "game_created": game_created,
            "dlc_created": dlc_created,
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
    if not args.apply or args.target is None:
        parser.error("the Dev seed requires explicit --apply and --target")
    _copy_files(args.target.resolve())
    result = _ensure_seed()
    result["fixture_files_present"] = all(
        (FIXTURE_SOURCE / path).is_file() for path in REQUIRED_FILES
    )
    result["files_copied"] = True
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
