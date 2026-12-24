"""Bounded main-ROM candidate selection for ScreenScraper hash lookups.

The scanner records every member of a captured source directory.  Only the
explicitly mapped cartridge platforms may use a direct ROM member below that
directory; every other platform keeps the established top-level restriction.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Final

from models.rom import RomFile

from .base_handler import UniversalPlatformSlug as UPS
from .ss_scan_state import ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG

MAX_SS_MAIN_FILE_CANDIDATES: Final = 4

# Folder members are intentionally opt-in.  These cartridge formats represent a
# single game file, unlike disc, PC, soundtrack, and multi-part platform layouts.
FOLDER_CARTRIDGE_EXTENSIONS: Final = {
    UPS.GB: frozenset({"gb"}),
    UPS.GBC: frozenset({"gbc"}),
    UPS.GBA: frozenset({"gba"}),
}


@dataclass(frozen=True)
class SSMainFileCandidate:
    """One defensible file fact that may identify a ROM through ScreenScraper."""

    file: RomFile
    relative_path: str
    is_direct_game_file: bool
    checksum_count: int
    is_folder_cartridge: bool

    @property
    def audit_label(self) -> str:
        """Return a path-only label suitable for scan logs."""
        return self.relative_path


def select_ss_main_file_candidates(
    files: list[RomFile], *, platform_slug: str, game_root: str
) -> tuple[SSMainFileCandidate, ...]:
    """Return a deterministic, bounded sequence of valid ScreenScraper inputs.

    A direct source file remains eligible everywhere.  Game Boy-family folders
    may additionally contribute direct child cartridge files with an explicitly
    permitted extension.  Recursive descendants never qualify, preventing a
    manual, soundtrack, or incidental asset from becoming a game identity.
    """
    root = PurePosixPath(game_root)
    try:
        platform = UPS(platform_slug)
    except ValueError:
        return ()

    folder_extensions = FOLDER_CARTRIDGE_EXTENSIONS.get(platform)
    top_level_extensions = ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG.get(platform)
    candidates: list[SSMainFileCandidate] = []

    for file in files:
        if file.file_size_bytes <= 0:
            continue

        file_path = PurePosixPath(file.file_path)
        full_path = file_path / file.file_name
        is_direct_game_file = full_path == root
        is_direct_folder_member = file_path == root
        extension = file.file_extension.lower()
        is_folder_cartridge = bool(
            folder_extensions
            and is_direct_folder_member
            and extension in folder_extensions
        )

        if folder_extensions is not None:
            # The extension allowlist only narrows the new folder-member path.
            # Direct source files retain their established archive eligibility.
            if not is_direct_game_file and not is_folder_cartridge:
                continue
        elif not file.is_top_level:
            continue
        elif top_level_extensions is not None and extension not in top_level_extensions:
            continue

        try:
            relative_path = full_path.relative_to(root).as_posix()
            if relative_path == ".":
                relative_path = file.file_name
        except ValueError:
            # A direct source file's root is the file itself.  Do not invent a
            # folder-relative member for paths outside the captured game root.
            if not is_direct_game_file:
                continue
            relative_path = file.file_name

        checksum_count = sum(
            bool(checksum)
            for checksum in (file.crc_hash, file.md5_hash, file.sha1_hash)
        )
        candidates.append(
            SSMainFileCandidate(
                file=file,
                relative_path=relative_path,
                is_direct_game_file=is_direct_game_file,
                checksum_count=checksum_count,
                is_folder_cartridge=is_folder_cartridge,
            )
        )

    candidates.sort(
        key=lambda candidate: (
            not candidate.is_direct_game_file,
            -candidate.checksum_count,
            candidate.relative_path.casefold(),
        )
    )
    return tuple(candidates[:MAX_SS_MAIN_FILE_CANDIDATES])
