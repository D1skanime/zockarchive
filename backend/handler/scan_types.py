from __future__ import annotations

import enum

from handler.scan_command import MappedScanCommand as _MappedScanCommand


@enum.unique
class ScanType(enum.StrEnum):
    NEW_PLATFORMS = "new_platforms"
    QUICK = "quick"
    UPDATE = "update"
    UNMATCHED = "unmatched"
    COMPLETE = "complete"
    HASHES = "hashes"


class MappedScanCommand(_MappedScanCommand):
    """Canonical scan command re-exported at the orchestration boundary."""


class MetadataSource(enum.StrEnum):
    IGDB = "igdb"
    MOBY = "moby"
    SS = "ss"
    RA = "ra"
    LAUNCHBOX = "launchbox"
    HASHEOUS = "hasheous"
    FLASHPOINT = "flashpoint"
    HLTB = "hltb"
    GAMELIST = "gamelist"
    LIBRETRO = "libretro"
    STEAM = "steam"
    SGDB = "sgdb"
    TGDB = "tgdb"
    PLAYMATCH = "playmatch"
