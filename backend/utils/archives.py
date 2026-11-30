# trunk-ignore-all(bandit/B404)

"""Compatibility facade for archive helpers and their legacy patch seams."""

import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path

import zipfile_inflate64  # trunk-ignore(ruff/F401): Patches zipfile Enhanced Deflate support

from config import SEVEN_ZIP_TIMEOUT
from logger.logger import log
from utils import archive_classification, archive_members, archive_readers, chd
from utils.archive_streaming import stream_extractor_until_idle

RAR_FILE_EXTENSIONS = archive_members.RAR_FILE_EXTENSIONS
COMPRESSED_MIME_TYPES = archive_classification.COMPRESSED_MIME_TYPES
CHD_SIGNATURE = chd.CHD_SIGNATURE
CHD_SIGNATURE_LENGTH = chd.CHD_SIGNATURE_LENGTH
CHD_MIN_HEADER_LENGTH = chd.CHD_MIN_HEADER_LENGTH
CHD_V5_HEADER_LENGTH = chd.CHD_V5_HEADER_LENGTH
CHD_VERSION_OFFSET = chd.CHD_VERSION_OFFSET
CHD_VERSION_LENGTH = chd.CHD_VERSION_LENGTH
CHD_V5_SHA1_OFFSET = chd.CHD_V5_SHA1_OFFSET
CHD_V5_SHA1_LENGTH = chd.CHD_V5_SHA1_LENGTH
CHD_V5_VERSION = chd.CHD_V5_VERSION
CHD_MIME_TYPE = chd.CHD_MIME_TYPE
FILE_READ_CHUNK_SIZE = archive_readers.FILE_READ_CHUNK_SIZE
ArchiveReadError = archive_members.ArchiveReadError

_MTREE_OCTAL_ESCAPE = archive_members._MTREE_OCTAL_ESCAPE
_BSDTAR_GLOB_METACHARACTERS = archive_members._BSDTAR_GLOB_METACHARACTERS
_MIME_DETECTOR = archive_classification._MIME_DETECTOR
_MIME_DETECTOR_LOCK = archive_classification._MIME_DETECTOR_LOCK

archive_subprocess_input = archive_readers.archive_subprocess_input
detect_mime_type = archive_classification.detect_mime_type
is_compressed_file = archive_classification.is_compressed_file
read_basic_file = archive_readers.read_basic_file
read_zip_file = archive_readers.read_zip_file
read_tar_file = archive_readers.read_tar_file
read_gz_file = archive_readers.read_gz_file
read_bz2_file = archive_readers.read_bz2_file
_iter_chunks = archive_readers._iter_chunks
read_zip_archive_files = archive_members.read_zip_archive_files
read_tar_archive_files = archive_members.read_tar_archive_files
_is_member_excluded = archive_members.is_member_excluded
_is_rar_archive = archive_members.is_rar_archive
_bsdtar_member_pattern = archive_members.bsdtar_member_pattern
_unescape_mtree_path = archive_members.unescape_mtree_path


def __getattr__(name: str) -> str:
    """Expose SEVEN_ZIP_PATH/BSDTAR_PATH as live reads of `archive_members`.

    A plain module-level assignment would freeze a copy of the string at
    import time, so a patch applied to either module after import would not
    be visible through the other name.
    """
    if name in ("SEVEN_ZIP_PATH", "BSDTAR_PATH"):
        return getattr(archive_members, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _command_dependencies() -> archive_members.ArchiveCommandDependencies:
    """Resolve command bindings from this facade at execution time.

    Tests and integrations patch these names through `utils.archives`. Leaves
    must never capture their own subprocess, logger, timeout, or stream helper.
    """
    return archive_members.ArchiveCommandDependencies(
        subprocess=subprocess,
        log=log,
        timeout=SEVEN_ZIP_TIMEOUT,
        stream_extractor_until_idle=stream_extractor_until_idle,
        error_type=ArchiveReadError,
    )


def _process_largest_7z_member(
    file_path: Path, fn_hash_update: Callable[[bytes | bytearray], None]
) -> bool:
    return archive_readers.process_largest_7z_member(
        file_path,
        fn_hash_update,
        subprocess_module=subprocess,
        log=log,
        timeout=SEVEN_ZIP_TIMEOUT,
        stream_extractor_until_idle=stream_extractor_until_idle,
        seven_zip_path=archive_members.SEVEN_ZIP_PATH,
    )


def process_7z_file(
    file_path: Path, fn_hash_update: Callable[[bytes | bytearray], None]
) -> None:
    if not _process_largest_7z_member(file_path, fn_hash_update):
        for chunk in read_basic_file(file_path):
            fn_hash_update(chunk)


def _stream_archive_members(
    file_path: Path, entries: list[tuple[str, int]]
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    yield from archive_members.stream_archive_members(
        file_path, entries, dependencies=_command_dependencies()
    )


def read_7z_archive_files(
    file_path: Path, excluded_names: list[str], excluded_exts: list[str]
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    yield from archive_members.read_7z_archive_files(
        file_path,
        excluded_names,
        excluded_exts,
        dependencies=_command_dependencies(),
    )


def read_rar_archive_files(
    file_path: Path, excluded_names: list[str], excluded_exts: list[str]
) -> Iterator[tuple[str, int, Iterator[bytes]]]:
    yield from archive_members.read_rar_archive_files(
        file_path,
        excluded_names,
        excluded_exts,
        dependencies=_command_dependencies(),
    )


def _list_rar_file_members(file_path: Path) -> list[tuple[str, int]]:
    return archive_members.list_rar_file_members(
        file_path, dependencies=_command_dependencies()
    )


def _archive_member_command(file_path: Path, member: str) -> list[str]:
    return archive_members.archive_member_command(file_path, member)


def _list_archive_file_members(file_path: Path) -> list[tuple[str, int]]:
    return archive_members.list_archive_file_members(
        file_path, dependencies=_command_dependencies()
    )


def _extract_member_to_dir(
    file_path: Path, member: str, dest_dir: Path, deadline: float
) -> Path | None:
    return archive_members.extract_member_to_dir(
        file_path, member, dest_dir, deadline, dependencies=_command_dependencies()
    )


def extract_largest_archive_member(file_path: Path, dest_dir: Path) -> Path | None:
    return archive_members.extract_largest_archive_member(
        file_path, dest_dir, dependencies=_command_dependencies()
    )


def is_chd_file(file_path: Path) -> bool:
    return chd.is_chd_file(file_path)


def extract_chd_hash(file_path: Path) -> str:
    return chd.extract_chd_hash(file_path)
