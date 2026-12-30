"""Conservative folder decisions over mapping-authorized observations.

The classifier never grants access or infers region. Callers may traverse only
collections; incomplete, mixed and conflicting evidence requires review.
"""

from __future__ import annotations

import re
import shlex
import stat
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal

from exceptions.storage_exceptions import StorageResolutionError
from handler.filesystem.disc_grouping import group_dreamcast_disc_archives
from handler.filesystem.pc_scan_inventory import collect_folder_inventory
from handler.filesystem.storage_policy import StorageOperation
from handler.storage.read_context import MappingReadContext

MAX_ENTRIES = 4096
MAX_DESCRIPTOR_BYTES = 64 * 1024
MAX_REFERENCES = 128
_DESCRIPTORS = {".m3u", ".cue", ".gdi"}
_DISC = re.compile(r"(?i)\b(?:disc|disk|cd)\s*\d+\b")


@dataclass(frozen=True, slots=True)
class FolderClassification:
    state: Literal["collection", "single_game", "uncertain"]
    reason: str
    evidence: tuple[str, ...] = ()
    protected_files: tuple[str, ...] = ()


def _reference_path(parent: PurePosixPath, value: str) -> str:
    value = value.strip().replace("\\", "/")
    path = PurePosixPath(value)
    if (
        not value
        or path.is_absolute()
        or ".." in path.parts
        or re.match(r"^[A-Za-z]:", value)
    ):
        raise ValueError("unsafe_reference")
    return (parent / path).as_posix()


def _references(suffix: str, content: str) -> list[str]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if suffix == ".m3u":
        return [line for line in lines if not line.startswith("#")]
    if suffix == ".cue":
        refs = []
        for line in lines:
            if re.match(r"(?i)^FILE\s", line):
                parts = shlex.split(line, posix=True)
                if len(parts) != 3:
                    raise ValueError("invalid_cue")
                refs.append(parts[1])
        return refs
    if not lines or not lines[0].isdigit() or int(lines[0]) != len(lines) - 1:
        raise ValueError("invalid_gdi")
    refs = []
    for line in lines[1:]:
        parts = shlex.split(line, posix=True)
        if len(parts) != 6 or not all(parts[i].isdigit() for i in (0, 1, 2, 3, 5)):
            raise ValueError("invalid_gdi")
        refs.append(parts[4])
    return refs


def _descriptor_group(context: MappingReadContext, path: str) -> set[str]:
    pending = [path]
    members: set[str] = set()
    while pending:
        current = pending.pop()
        if current in members or len(members) >= MAX_REFERENCES:
            raise ValueError("duplicate_or_reference_limit")
        members.add(current)
        suffix = PurePosixPath(current).suffix.lower()
        with context.open(StorageOperation.READ, current) as capability:
            with capability.binary_file() as source:
                if suffix not in _DESCRIPTORS:
                    continue
                content = source.read(MAX_DESCRIPTOR_BYTES + 1)
        if len(content) > MAX_DESCRIPTOR_BYTES:
            raise ValueError("descriptor_too_large")
        refs = _references(suffix, content.decode("utf-8-sig"))
        if not refs or len(refs) + len(members) + len(pending) > MAX_REFERENCES:
            raise ValueError("empty_or_reference_limit")
        parent = PurePosixPath(current).parent
        pending.extend(_reference_path(parent, ref) for ref in refs)
    return members


def classify_folder(
    context: MappingReadContext,
    relative_path: str,
    platform_slug: str,
    primary_extensions: set[str] | frozenset[str],
    child_states: tuple[tuple[str, str], ...] = (),
) -> FolderClassification:
    """Classify one bounded listing, with optional independently classified children.

    Extensions come from the platform scanner. Child states must correspond to
    this listing and are advisory until the caller validates inventory freshness.
    """
    try:
        with context.open(StorageOperation.SCAN, relative_path) as directory:
            listing = directory.scan_bounded(MAX_ENTRIES)
        if not listing.complete:
            return FolderClassification("uncertain", listing.reason or "incomplete")
        files = {e.name for e in listing.entries if stat.S_ISREG(e.metadata.st_mode)}
        dirs = {e.name for e in listing.entries if stat.S_ISDIR(e.metadata.st_mode)}
        base = PurePosixPath(relative_path)
        descriptor_names = {
            name for name in files if PurePosixPath(name).suffix.lower() in _DESCRIPTORS
        }
        groups = []
        for name in sorted(descriptor_names):
            groups.append(_descriptor_group(context, (base / name).as_posix()))
        # A playlist may own descriptors; independent descriptors may not overlap.
        roots = [
            group for group in groups if not any(group < other for other in groups)
        ]
        if any(a & b for i, a in enumerate(roots) for b in roots[i + 1 :]):
            return FolderClassification("uncertain", "overlapping_descriptors")
        protected = set().union(*roots) if roots else set()
        extensions = {
            ext.lower() if ext.startswith(".") else "." + ext.lower()
            for ext in primary_extensions
        }
        primary = {
            name
            for name in files
            if PurePosixPath(name).suffix.lower() in extensions
            and (base / name).as_posix() not in protected
        }
        if platform_slug == "ps3" and "PS3_GAME" in dirs:
            with context.open(
                StorageOperation.READ, (base / "PS3_GAME/PARAM.SFO").as_posix()
            ) as marker:
                with marker.binary_file() as source:
                    if not source.read(1):
                        return FolderClassification("uncertain", "empty_ps3_marker")
            if (
                primary
                or roots
                or any(
                    name != "PS3_GAME"
                    for name, state in child_states
                    if state in {"collection", "single_game"}
                )
            ):
                return FolderClassification("uncertain", "mixed_ps3_structure")
            return FolderClassification(
                "single_game", "ps3_game_marker", ("mapped_param_sfo",)
            )
        if platform_slug in {"win", "windows", "pc"}:
            inventory = collect_folder_inventory(
                context.open, relative_path, check=lambda: None
            )
            if not inventory.complete:
                return FolderClassification(
                    "uncertain", inventory.reason or "incomplete_pc_inventory"
                )
            installers = [
                e
                for e in inventory.observations
                if e.kind == "file"
                and PurePosixPath(e.relative_path).suffix.lower() in {".exe", ".msi"}
            ]
            payload = [
                e
                for e in inventory.observations
                if e.kind == "file" and e not in installers
            ]
            if len(installers) == 1 and payload and not child_states:
                return FolderClassification(
                    "single_game", "pc_installer_payload", ("complete_pc_inventory",)
                )
            return FolderClassification("uncertain", "pc_structure_requires_review")
        if roots:
            ungrouped = {
                name for name in files if (base / name).as_posix() not in protected
            }
            if (
                len(roots) != 1
                or primary
                or ungrouped
                or dirs
                - {
                    PurePosixPath(p).relative_to(base).parts[0]
                    for p in protected
                    if len(PurePosixPath(p).relative_to(base).parts) > 1
                }
            ):
                return FolderClassification("uncertain", "mixed_descriptor_groups")
            return FolderClassification(
                "single_game",
                "verified_descriptor_group",
                ("bounded_references",),
                tuple(sorted(protected)),
            )
        grouping = group_dreamcast_disc_archives(platform_slug, sorted(primary))
        if any(item.get("grouped_source_files") for item in grouping):
            if len(grouping) == 1 and not dirs and files == primary:
                return FolderClassification(
                    "single_game",
                    "dreamcast_disc_group",
                    ("complete_disc_sequence",),
                    tuple(grouping[0]["grouped_source_files"]),
                )
            return FolderClassification("uncertain", "mixed_disc_group")
        if any(_DISC.search(PurePosixPath(name).stem) for name in primary):
            return FolderClassification("uncertain", "possible_multidisc")
        child_map = dict(child_states)
        if (
            len(child_map) != len(child_states)
            or not set(child_map) <= dirs
            or any(
                state not in {"collection", "single_game", "uncertain"}
                for state in child_map.values()
            )
        ):
            return FolderClassification("uncertain", "invalid_child_observations")
        known = sum(
            state in {"collection", "single_game"} for state in child_map.values()
        )
        if dirs and (
            set(child_map) != dirs
            or any(state == "uncertain" for state in child_map.values())
        ):
            return FolderClassification("uncertain", "unresolved_child_structure")
        if len(primary) + known >= 2 and not (files - primary):
            return FolderClassification(
                "collection",
                "independent_games",
                ("platform_primary_or_child_structure",),
            )
        if len(primary) == 1 and not dirs and files == primary:
            return FolderClassification(
                "single_game", "one_primary_file", ("platform_primary",)
            )
        return FolderClassification("uncertain", "insufficient_or_mixed_evidence")
    except (OSError, StorageResolutionError, ValueError, UnicodeError):
        return FolderClassification("uncertain", "unsafe_or_unreadable_evidence")
