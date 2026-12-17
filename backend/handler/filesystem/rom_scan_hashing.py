"""Hash and archive-member discovery used by :mod:`rom_scan`."""

from __future__ import annotations

import asyncio
import binascii
import fnmatch
import hashlib
import zlib
from pathlib import Path
from typing import TYPE_CHECKING, Any

from anyio import Path as AnyioPath

from config.config_manager import (
    DEFAULT_EXCLUDED_EXTENSIONS,
    DEFAULT_EXCLUDED_FILES,
)
from config.config_manager import config_manager as cm
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from models.base import compute_file_extension
from utils.archives import (
    ArchiveReadError,
    detect_mime_type,
    extract_chd_hash,
    is_chd_file,
    process_7z_file,
    read_basic_file,
    read_bz2_file,
    read_gz_file,
    read_tar_file,
    read_zip_file,
)
from utils.filesystem import iter_files
from utils.hashing import crc32_to_hex

from .archive_recovery import note_incomplete_archive
from .rom_scan import (
    DEFAULT_CRC_C,
    DEFAULT_MD5_H_DIGEST,
    DEFAULT_SHA1_H_DIGEST,
    FileHash,
    ParsedRomFiles,
    make_file_hash,
)

if TYPE_CHECKING:
    from models.rom import Rom

    from .roms_handler import FSRomsHandler


NON_HASHABLE_PLATFORMS = frozenset(
    (
        UPS.AMAZON_ALEXA,
        UPS.AMAZON_FIRE_TV,
        UPS.ANDROID,
        UPS.GEAR_VR,
        UPS.IOS,
        UPS.IPAD,
        UPS.LINUX,
        UPS.MAC,
        UPS.META_QUEST_2,
        UPS.META_QUEST_3,
        UPS.OCULUS_GO,
        UPS.OCULUS_QUEST,
        UPS.OCULUS_RIFT,
        UPS.PS3,
        UPS.PS4,
        UPS.PS5,
        UPS.PSVR,
        UPS.PSVR2,
        UPS.SERIES_X_S,
        UPS.SWITCH,
        UPS.SWITCH_2,
        UPS.WIIU,
        UPS.WIN,
        UPS.XBOX360,
        UPS.XBOXONE,
        UPS.SERIES_X_S,
    )
)


async def get_rom_files(
    handler: FSRomsHandler,
    rom: Rom,
    calculate_hashes: bool,
    archive_readers,
    source_name: str | None = None,
) -> ParsedRomFiles:
    """Discover catalog rows and hashes without owning handler policy or state."""
    from adapters.services.rahasher import RAHasherService
    from handler.metadata import meta_ra_handler

    scan_name = source_name or rom.fs_name
    rel_roms_path = handler.get_roms_fs_structure(rom.platform.fs_slug)
    abs_fs_path = (
        handler.base_path if not rel_roms_path else handler.validate_path(rel_roms_path)
    )
    rom_files = []
    hashable_platform = (
        rom.platform_slug not in NON_HASHABLE_PLATFORMS and calculate_hashes
    )
    cnfg = cm.get_config()
    rom_crc_c, rom_ra_h = 0, ""
    rom_md5_h = hashlib.md5(usedforsecurity=False) if calculate_hashes else None
    rom_sha1_h = hashlib.sha1(usedforsecurity=False) if calculate_hashes else None
    rom_dir = Path(abs_fs_path, scan_name)
    extension = compute_file_extension(scan_name)
    rom_ext = f".{extension.lower()}" if extension else ""

    if await AnyioPath(f"{abs_fs_path}/{scan_name}").is_dir():
        if calculate_hashes:
            ra_platform = meta_ra_handler.get_platform(rom.platform_slug)
            if ra_platform and ra_platform["ra_id"]:

                def largest_chd_file() -> Path | None:
                    chds = sorted(
                        (path for path in rom_dir.iterdir() if is_chd_file(path)),
                        key=lambda path: path.stat().st_size,
                        reverse=True,
                    )
                    return chds[0] if chds else None

                chd_file = await asyncio.to_thread(largest_chd_file)
                ra_path = (
                    str(chd_file)
                    if chd_file and chd_file.is_file()
                    else f"{abs_fs_path}/{scan_name}/*"
                )
                rom_ra_h = await RAHasherService().calculate_hash(ra_platform, ra_path)
        for f_path, file_name in iter_files(
            f"{abs_fs_path}/{scan_name}", recursive=True
        ):
            f_rom_dir = Path(f_path, scan_name)
            file_name_lower = file_name.lower()
            if (
                file_name_lower.endswith(".nfo") and rom.platform_slug != UPS.WIN
            ) or any(
                file_name_lower.endswith("." + ext)
                for ext in cnfg.EXCLUDED_MULTI_PARTS_EXT
            ):
                continue
            if any(
                file_name == excluded or fnmatch.fnmatch(file_name, excluded)
                for excluded in cnfg.EXCLUDED_MULTI_PARTS_FILES
            ):
                continue
            is_top_level = f_path.samefile(Path(abs_fs_path, scan_name))
            if hashable_platform:
                try:
                    if is_top_level:
                        result = await asyncio.to_thread(
                            handler._calculate_rom_hashes,
                            Path(f_path, file_name),
                            rom_crc_c,
                            rom_md5_h,
                            rom_sha1_h,
                        )
                        crc_c, rom_crc_c, md5_h, rom_md5_h, sha1_h, rom_sha1_h = result
                    else:
                        crc_c, _, md5_h, _, sha1_h, _ = await asyncio.to_thread(
                            handler._calculate_rom_hashes, Path(f_path, file_name)
                        )
                except zlib.error:
                    crc_c, md5_h, sha1_h = (
                        0,
                        hashlib.md5(usedforsecurity=False),
                        hashlib.sha1(usedforsecurity=False),
                    )
                file_hash = make_file_hash(
                    crc_c,
                    md5_h,
                    sha1_h,
                    extract_chd_hash(f_rom_dir) if is_chd_file(f_rom_dir) else "",
                )
            else:
                file_hash = FileHash(
                    crc_hash="", md5_hash="", sha1_hash="", chd_sha1_hash=""
                )
            rom_files.append(
                handler._build_rom_file(
                    rom, f_path.relative_to(handler.base_path), file_name, file_hash
                )
            )
    elif hashable_platform and rom_ext in archive_readers:
        assert rom_md5_h is not None and rom_sha1_h is not None
        members, rom_crc_c, archive_md5_h, archive_sha1_h = await asyncio.to_thread(
            _hash_archive_members,
            archive_readers[rom_ext],
            rom_dir,
            scan_name,
            rom_crc_c,
            rom_md5_h,
            rom_sha1_h,
        )
        if members:
            rom_md5_h, rom_sha1_h = archive_md5_h, archive_sha1_h
            if calculate_hashes:
                ra_platform = meta_ra_handler.get_platform(rom.platform_slug)
                if ra_platform and ra_platform["ra_id"]:
                    rom_ra_h = await RAHasherService().calculate_hash(
                        ra_platform, f"{abs_fs_path}/{scan_name}"
                    )
            rom_files.append(
                handler._build_rom_file(
                    rom,
                    Path(rel_roms_path),
                    scan_name,
                    make_file_hash(rom_crc_c, rom_md5_h, rom_sha1_h),
                    archive_members=members,
                )
            )
        else:

            def hash_raw_archive(crc: int) -> int:
                for chunk in read_basic_file(rom_dir):
                    crc = binascii.crc32(chunk, crc)
                    if rom_md5_h:
                        rom_md5_h.update(chunk)
                    if rom_sha1_h:
                        rom_sha1_h.update(chunk)
                return crc

            rom_crc_c = await asyncio.to_thread(hash_raw_archive, rom_crc_c)
            rom_files.append(
                handler._build_rom_file(
                    rom,
                    Path(rel_roms_path),
                    scan_name,
                    make_file_hash(rom_crc_c, rom_md5_h, rom_sha1_h),
                )
            )
    elif hashable_platform:
        try:
            crc_c, _, md5_h, _, sha1_h, _ = await asyncio.to_thread(
                handler._calculate_rom_hashes, Path(abs_fs_path, scan_name)
            )
        except zlib.error:
            crc_c, md5_h, sha1_h = (
                0,
                hashlib.md5(usedforsecurity=False),
                hashlib.sha1(usedforsecurity=False),
            )
        rom_crc_c, rom_md5_h, rom_sha1_h = crc_c, md5_h, sha1_h
        if calculate_hashes:
            ra_platform = meta_ra_handler.get_platform(rom.platform_slug)
            if ra_platform and ra_platform["ra_id"]:
                rom_ra_h = await RAHasherService().calculate_hash(
                    ra_platform, f"{abs_fs_path}/{scan_name}"
                )
        file_hash = make_file_hash(
            crc_c,
            md5_h,
            sha1_h,
            extract_chd_hash(rom_dir) if is_chd_file(rom_dir) else "",
        )
        rom_files.append(
            handler._build_rom_file(rom, Path(rel_roms_path), scan_name, file_hash)
        )
    else:
        file_hash = FileHash(crc_hash="", md5_hash="", sha1_hash="", chd_sha1_hash="")
        rom_files.append(
            handler._build_rom_file(rom, Path(rel_roms_path), scan_name, file_hash)
        )
    return ParsedRomFiles(
        rom_files,
        crc32_to_hex(rom_crc_c) if rom_crc_c != DEFAULT_CRC_C else "",
        (
            rom_md5_h.hexdigest()
            if rom_md5_h and rom_md5_h.digest() != DEFAULT_MD5_H_DIGEST
            else ""
        ),
        (
            rom_sha1_h.hexdigest()
            if rom_sha1_h and rom_sha1_h.digest() != DEFAULT_SHA1_H_DIGEST
            else ""
        ),
        rom_ra_h,
    )


def _hash_archive_members(
    reader, rom_dir: Path, fs_name: str, crc: int, md5_h: Any, sha1_h: Any
):
    """Hash archive members, retaining raw-container fallback state on failure."""
    original_crc, original_md5_h, original_sha1_h = crc, md5_h, sha1_h
    md5_h, sha1_h, members = md5_h.copy(), sha1_h.copy(), []
    try:
        for name, size, chunks in reader(
            rom_dir, DEFAULT_EXCLUDED_FILES, DEFAULT_EXCLUDED_EXTENSIONS
        ):
            member_crc = 0
            member_md5, member_sha1 = hashlib.md5(usedforsecurity=False), hashlib.sha1(
                usedforsecurity=False
            )
            for chunk in chunks:
                crc, member_crc = binascii.crc32(chunk, crc), binascii.crc32(
                    chunk, member_crc
                )
                md5_h.update(chunk)
                sha1_h.update(chunk)
                member_md5.update(chunk)
                member_sha1.update(chunk)
            members.append(
                {
                    "name": name,
                    "size": size,
                    "crc_hash": crc32_to_hex(member_crc),
                    "md5_hash": member_md5.hexdigest(),
                    "sha1_hash": member_sha1.hexdigest(),
                }
            )
    except ArchiveReadError:
        note_incomplete_archive(fs_name)
        return [], original_crc, original_md5_h, original_sha1_h
    return members, crc, md5_h, sha1_h


def calculate_rom_hashes(
    handler: FSRomsHandler,
    file_path: Path,
    rom_crc_c: int = 0,
    rom_md5_h: Any = None,
    rom_sha1_h: Any = None,
):
    """Hash one file and optionally fold it into its top-level ROM hash."""
    extension = file_path.suffix.lower()
    try:
        file_type, crc_c = detect_mime_type(file_path), 0
        md5_h, sha1_h = hashlib.md5(usedforsecurity=False), hashlib.sha1(
            usedforsecurity=False
        )
        accumulate = rom_md5_h is not None and rom_sha1_h is not None

        def update(chunk: bytes | bytearray):
            nonlocal crc_c, rom_crc_c
            md5_h.update(chunk)
            sha1_h.update(chunk)
            crc_c = binascii.crc32(chunk, crc_c)
            if accumulate:
                rom_md5_h.update(chunk)
                rom_sha1_h.update(chunk)
                rom_crc_c = binascii.crc32(chunk, rom_crc_c)

        if extension == ".zip" or file_type == "application/zip":
            with handler.open_rom_read(
                str(file_path.relative_to(handler.base_path))
            ) as source:
                for chunk in read_zip_file(source):
                    update(chunk)
        elif extension == ".tar" or file_type == "application/x-tar":
            for chunk in read_tar_file(file_path):
                update(chunk)
        elif extension == ".gz" or file_type == "application/x-gzip":
            for chunk in read_gz_file(file_path):
                update(chunk)
        elif extension == ".7z" or file_type == "application/x-7z-compressed":
            process_7z_file(file_path=file_path, fn_hash_update=update)
        elif extension == ".bz2" or file_type == "application/x-bzip2":
            for chunk in read_bz2_file(file_path):
                update(chunk)
        else:
            for chunk in read_basic_file(file_path):
                update(chunk)
        return crc_c, rom_crc_c, md5_h, rom_md5_h, sha1_h, rom_sha1_h
    except (FileNotFoundError, PermissionError):
        return (
            0,
            rom_crc_c,
            hashlib.md5(usedforsecurity=False),
            rom_md5_h,
            hashlib.sha1(usedforsecurity=False),
            rom_sha1_h,
        )
