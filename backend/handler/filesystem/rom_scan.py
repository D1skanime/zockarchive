"""ROM scan helpers used behind the stable filesystem handler facade."""

from __future__ import annotations

import fnmatch
import hashlib
import os
import re
from collections.abc import Mapping, Set
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypedDict

from models.rom import Rom, RomFile, RomFileCategory, TrackMeta
from utils.hashing import crc32_to_hex

from .rom_category import category_matches

if TYPE_CHECKING:
    from .roms_handler import FSRomsHandler


class FileHash(TypedDict):
    crc_hash: str
    md5_hash: str
    sha1_hash: str
    chd_sha1_hash: str


@dataclass(frozen=True)
class ParsedTags:
    version: str
    revision: str
    regions: list[str]
    languages: list[str]
    other_tags: list[str]


@dataclass(frozen=True)
class ParsedRomFiles:
    rom_files: list[RomFile]
    crc_hash: str
    md5_hash: str
    sha1_hash: str
    ra_hash: str


DEFAULT_CRC_C = 0
DEFAULT_MD5_H_DIGEST = hashlib.md5(usedforsecurity=False).digest()
DEFAULT_SHA1_H_DIGEST = hashlib.sha1(usedforsecurity=False).digest()
GENERIC_TAG_REGEX = re.compile(r"\(([^)]+)\)|\[([^]]+)\]")
VERSION_TAG_REGEX = re.compile(r"^(?:version|ver|v)(?:[\s._-](.*)|([.\d].*))", re.I)
REGION_TAG_REGEX = re.compile(r"^reg[\s|-](.*)$", re.I)
REVISION_TAG_REGEX = re.compile(r"^rev[\s|-](.*)$", re.I)


def make_file_hash(
    crc_c: int, md5_h: Any, sha1_h: Any, chd_sha1_hash: str = ""
) -> FileHash:
    """Build a hash projection without values from untouched hashers."""
    return FileHash(
        crc_hash=crc32_to_hex(crc_c) if crc_c != DEFAULT_CRC_C else "",
        md5_hash=md5_h.hexdigest() if md5_h.digest() != DEFAULT_MD5_H_DIGEST else "",
        sha1_hash=(
            sha1_h.hexdigest() if sha1_h.digest() != DEFAULT_SHA1_H_DIGEST else ""
        ),
        chd_sha1_hash=chd_sha1_hash,
    )


def parse_tags(
    fs_name: str,
    regions_by_shortcode: Mapping[str, str],
    regions_name_keys: Set[str],
    languages_by_shortcode: Mapping[str, str],
    languages_name_keys: Set[str],
) -> ParsedTags:
    """Parse filename tags with the handler's configured language mappings."""
    tags = [
        chunk.strip()
        for tag in (
            match[0] or match[1] for match in GENERIC_TAG_REGEX.findall(fs_name)
        )
        for chunk in tag.split(",")
    ]
    regions, languages, other_tags = [], [], []
    version = revision = ""
    for raw_tag in tags:
        lower_tag = raw_tag.lower()
        if raw_tag in regions_by_shortcode:
            regions.append(regions_by_shortcode[raw_tag])
        elif lower_tag in regions_name_keys:
            regions.append(raw_tag)
        elif raw_tag in languages_by_shortcode:
            languages.append(languages_by_shortcode[raw_tag])
        elif lower_tag in languages_name_keys:
            languages.append(raw_tag)
        elif version_match := VERSION_TAG_REGEX.match(raw_tag):
            version = (version_match[1] or version_match[2] or "").strip()
        elif region_match := REGION_TAG_REGEX.match(raw_tag):
            region = region_match[1]
            regions.append(regions_by_shortcode.get(region, region))
        elif revision_match := REVISION_TAG_REGEX.match(raw_tag):
            revision = revision_match[1]
        else:
            other_tags.append(raw_tag)
    return ParsedTags(version, revision, regions, languages, other_tags)


def exclude_multi_roms(roms: list[str], excluded_names: list[str]) -> list[str]:
    """Remove configured multi-ROM names and filename patterns."""
    patterns = [excluded_name.lower().strip() for excluded_name in excluded_names]
    return [
        rom
        for rom in roms
        if (normalized := rom.strip().lower()) not in patterns
        and not any(fnmatch.fnmatch(normalized, pattern) for pattern in patterns)
    ]


def build_rom_file(
    handler: FSRomsHandler,
    rom: Rom,
    rom_path: Path,
    file_name: str,
    file_hash: FileHash,
    file_size_bytes: int | None = None,
    last_modified: float | None = None,
    archive_members: list[dict[str, Any]] | None = None,
) -> RomFile:
    """Persist mapped-root logical paths while reading via the narrowed handler."""
    abs_file_path = Path(handler.base_path, rom_path, file_name)
    path_parts_lower = list(map(str.lower, rom_path.parts))
    matching_category = next(
        (
            category
            for category in RomFileCategory
            if category_matches(category.value, path_parts_lower)
        ),
        None,
    )
    # Switch package releases often identify updates in a named subfolder.
    if (
        matching_category is None
        and rom.platform_slug in {"switch", "switch-2"}
        and Path(file_name).suffix.lower() in {".nsp", ".nsz", ".xci", ".xcz"}
    ):
        parts = list(rom_path.parts)
        if rom.fs_name in parts:
            nested = parts[parts.index(rom.fs_name) + 1 :]
            if any(
                re.search(r"(?i)(?<![a-z0-9])updates?(?![a-z0-9])", part)
                for part in nested
            ):
                matching_category = RomFileCategory.UPDATE
            elif nested:
                matching_category = RomFileCategory.GAME
    track_meta = None
    if matching_category == RomFileCategory.SOUNDTRACK:
        from utils.audio_tags import (
            extract_audio_meta,
            is_allowed_audio_file,
            track_meta_columns,
        )

        if is_allowed_audio_file(file_name) and (
            meta := extract_audio_meta(str(abs_file_path))
        ):
            track_meta = TrackMeta(rom_id=rom.id, **track_meta_columns(meta))
    return RomFile(
        rom=rom,
        rom_id=rom.id,
        file_name=file_name,
        file_path=str(Path(handler._logical_root, rom_path)),
        file_size_bytes=(
            file_size_bytes
            if file_size_bytes is not None
            else os.stat(abs_file_path).st_size
        ),
        last_modified=(
            last_modified
            if last_modified is not None
            else os.path.getmtime(abs_file_path)
        ),
        category=matching_category,
        track_meta=track_meta,
        crc_hash=file_hash["crc_hash"],
        md5_hash=file_hash["md5_hash"],
        sha1_hash=file_hash["sha1_hash"],
        chd_sha1_hash=file_hash["chd_sha1_hash"],
        archive_members=archive_members,
    )


async def get_rom_files(
    handler: FSRomsHandler,
    rom: Rom,
    calculate_hashes: bool,
    archive_readers,
    source_name: str | None = None,
):
    """Defer hash implementation to avoid an import cycle with facade types."""
    from .rom_scan_hashing import get_rom_files as discover_rom_files

    return await discover_rom_files(
        handler, rom, calculate_hashes, archive_readers, source_name
    )


def calculate_rom_hashes(
    handler: FSRomsHandler,
    file_path: Path,
    rom_crc_c: int = 0,
    rom_md5_h: Any = None,
    rom_sha1_h: Any = None,
):
    """Defer hash implementation while the facade owns its monkeypatch seam."""
    from .rom_scan_hashing import calculate_rom_hashes as hash_file

    return hash_file(handler, file_path, rom_crc_c, rom_md5_h, rom_sha1_h)
