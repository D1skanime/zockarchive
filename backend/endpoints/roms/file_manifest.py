"""Catalog-file predicates shared by ROM file routes.

These helpers translate the two legacy catalog path shapes to the scanner's
game-relative manifest member and expose the effective manual classification.
"""

from pathlib import PurePath

from models.rom import DownloadCategory


def catalog_file_manifest_path(rom, file) -> str:
    """Return the manifest path for a catalogued file without path guessing."""
    file_path = PurePath(file.full_path)
    # Legacy catalog rows can retain a platform-prefixed ``Rom.full_path``
    # while their files are stored beneath ``fs_name`` alone. The scanner
    # persists manifest members relative to the game directory in both cases.
    for root in (PurePath(rom.full_path), PurePath(rom.fs_name)):
        if file_path.parts[: len(root.parts)] == root.parts:
            return PurePath(*file_path.parts[len(root.parts) :]).as_posix()
    return file.file_name


def is_catalog_manual(rom, file) -> bool:
    """Return whether a persisted member override exposes a document as a manual."""
    relative_path = catalog_file_manifest_path(rom, file)
    return any(
        member.relative_path == relative_path
        and member.download_category == DownloadCategory.MANUAL
        for component in rom.components
        for member in component.manifest_members
        if not member.missing_from_fs
    )
