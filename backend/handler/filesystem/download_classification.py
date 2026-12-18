"""Deterministic download facts derived from scanned component manifests.

This module consumes only component and member facts. It does not open sources,
apply size thresholds, or rely on a folder's member count, so dialog previews
remain cheap and the scan lifecycle remains the sole classification owner.
"""

from __future__ import annotations

from pathlib import PurePosixPath

from models.rom import (
    DownloadCategory,
    DownloadMemberClassification,
    DownloadReadiness,
    RomComponent,
    RomComponentKind,
)

ARCHIVE_EXTENSIONS = frozenset({".7z", ".gz", ".rar", ".tar", ".zip"})
INSTALLER_EXTENSIONS = frozenset({".exe", ".msi", ".bin"})
MANUAL_TOKENS = frozenset({"guide", "handbook", "manual", "readme"})
ARTBOOK_TOKENS = frozenset({"artbook", "art-book", "bonus", "extras"})
SOUNDTRACK_TOKENS = frozenset({"music", "ost", "soundtrack", "soundtracks"})


def classify_download_component(component: RomComponent) -> RomComponent:
    """Populate scan-derived category and browser-readiness facts in place."""
    component.download_readiness = _readiness(component)
    for member in component.manifest_members:
        member.detected_download_category = _category(component, member.relative_path)
        member.download_classification = _member_classification(
            component, member.relative_path
        )
    return component


def _readiness(component: RomComponent) -> DownloadReadiness:
    paths = {member.relative_path.lower() for member in component.manifest_members}
    # Independent PS3 markers establish a directory-bound main game. A lone
    # supplementary directory does not make an otherwise browser-ready game so.
    has_ps3_disc = any(path.endswith("ps3_disc.sfb") for path in paths)
    has_param = any("ps3_game/param.sfo" in path for path in paths)
    has_eboot = any("ps3_game/usrdir/eboot.bin" in path for path in paths)
    if has_ps3_disc and has_param and has_eboot:
        return DownloadReadiness.STRUCTURE_BOUND
    return DownloadReadiness.BROWSER_READY


def _category(component: RomComponent, relative_path: str) -> DownloadCategory:
    parts = _path_parts(relative_path)
    filename = parts[-1] if parts else ""
    if component.kind in {RomComponentKind.UPDATE, RomComponentKind.HOTFIX}:
        return DownloadCategory.UPDATES_PATCHES
    if component.kind is RomComponentKind.DLC:
        return (
            DownloadCategory.EXPANSIONS
            if _is_expansion(component.relative_path, parts)
            else DownloadCategory.DLCS
        )
    if _contains_token(parts, SOUNDTRACK_TOKENS):
        return DownloadCategory.SOUNDTRACK
    if PurePosixPath(filename).suffix == ".pdf" and _contains_token(
        parts, MANUAL_TOKENS
    ):
        return DownloadCategory.MANUAL
    if _contains_token(parts, ARTBOOK_TOKENS):
        return DownloadCategory.ARTBOOK_EXTRAS
    if component.kind in {RomComponentKind.BASE, RomComponentKind.FOLDER}:
        return DownloadCategory.MAIN_GAME
    return DownloadCategory.UNASSIGNED


def _member_classification(
    component: RomComponent, relative_path: str
) -> DownloadMemberClassification:
    extension = PurePosixPath(relative_path).suffix.lower()
    if extension in ARCHIVE_EXTENSIONS:
        return DownloadMemberClassification.ARCHIVE
    if extension in INSTALLER_EXTENSIONS:
        return DownloadMemberClassification.INSTALLER
    if component.kind is RomComponentKind.BASE:
        return DownloadMemberClassification.MAIN_GAME
    return DownloadMemberClassification.UNASSIGNED


def _is_expansion(component_path: str, parts: tuple[str, ...]) -> bool:
    return _contains_token(parts, frozenset({"expansion", "expansions"})) or (
        component_path.lower().startswith(("expansion/", "expansions/"))
    )


def _contains_token(parts: tuple[str, ...], tokens: frozenset[str]) -> bool:
    return any(
        token in PurePosixPath(part).stem.lower().replace("_", "-").split("-")
        for part in parts
        for token in tokens
    )


def _path_parts(relative_path: str) -> tuple[str, ...]:
    path = PurePosixPath(relative_path)
    return tuple(part.lower() for part in path.parts if part not in {".", ""})
