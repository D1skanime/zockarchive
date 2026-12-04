import binascii
import hashlib
import os
import stat
import zipfile
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, NotRequired, TypedDict

from config.config_manager import config_manager as cm
from exceptions.fs_exceptions import (
    RomAlreadyExistsException,
    RomsNotFoundException,
)
from exceptions.storage_exceptions import (
    MissingStorageTargetError,
    StorageResolutionError,
)
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from models.platform import Platform
from models.rom import (
    Rom,
    RomFile,
)
from utils.archives import (
    ArchiveReadError,
    read_7z_archive_files,
    read_rar_archive_files,
    read_tar_archive_files,
    read_zip_archive_files,
)
from utils.platform_slugs import resolve_filesystem_slug

from . import rom_category as _rom_category
from .base_handler import (
    LANGUAGES_BY_SHORTCODE,
    LANGUAGES_NAME_KEYS,
    REGIONS_BY_SHORTCODE,
    REGIONS_NAME_KEYS,
    ExternalFSHandler,
)
from .catalog_scan_exclusions import filter_catalog_scan_candidates
from .disc_grouping import group_dreamcast_disc_archives
from .download_manifest_transfer import (
    DownloadManifestMemberEvidence,
    DownloadManifestTransferLease,
    DownloadManifestTransferState,
)
from .pc_scan_inventory import parse_pc_component_layout as parse_pc_component_layout
from .rom_scan import (
    FileHash,
    ParsedRomFiles,
    ParsedTags,
    build_rom_file,
    calculate_rom_hashes,
    exclude_multi_roms,
    get_rom_files,
)
from .rom_scan import make_file_hash as _make_file_hash
from .rom_scan import (
    parse_tags,
)
from .roms_handler_downloads import (
    RomsDownloadManifestMixin,
    _download_manifest_transfer_limiter,
)
from .storage_policy import (
    ExternalStorageDescriptor,
    StorageOperation,
    _create_external_descriptor,
)
from .storage_resolver import resolve_directory

# Preserve the import surface of this former single module.  These aliases keep
# callers and monkeypatch seams on the facade while the implementation lives in
# focused leaf modules.
category_matches = _rom_category.category_matches

__all__ = [
    "DownloadManifestMemberEvidence",
    "DownloadManifestTransferLease",
    "DownloadManifestTransferState",
    "FSRom",
    "FSRomsHandler",
    "ParsedRomFiles",
    "ParsedTags",
    "_download_manifest_transfer_limiter",
    "category_matches",
    "parse_pc_component_layout",
]

if TYPE_CHECKING:
    from handler.storage.read_context import MappingReadContext


PICO8_CARTRIDGE_EXTENSION = ".p8.png"


class FSRom(TypedDict):
    scan_relative_path: NotRequired[str]
    logical_fs_path: NotRequired[str]
    source_directory_identity: NotRequired[dict[str, int]]
    mapping_nested_proof_state: NotRequired[str]
    fs_name: str
    flat: bool
    nested: bool
    files: list[RomFile]
    crc_hash: str
    md5_hash: str
    sha1_hash: str
    ra_hash: str
    grouped_source_files: NotRequired[list[str]]


ARCHIVE_READERS = {
    ".zip": read_zip_archive_files,
    ".tar": read_tar_archive_files,
    ".tar.gz": read_tar_archive_files,
    ".tgz": read_tar_archive_files,
    ".tar.bz2": read_tar_archive_files,
    ".tbz2": read_tar_archive_files,
    ".tar.xz": read_tar_archive_files,
    ".txz": read_tar_archive_files,
    ".7z": read_7z_archive_files,
    ".rar": read_rar_archive_files,
}


class FSRomsHandler(RomsDownloadManifestMixin, ExternalFSHandler):
    def __init__(self, storage: ExternalStorageDescriptor | None = None) -> None:
        if storage is None:
            from handler.filesystem import legacy_external_storage

            storage = legacy_external_storage
        super().__init__(base_path=Path(storage._root_path), storage=storage)
        self._logical_root = ""
        self._selected_rom_name: str | None = None
        self._inventory_mapping_id: int | None = None
        self._inventory_revision = 0
        self._inventory_prefix = ""

    @property
    def _manifest_transfer_limiter(self):
        """Resolve the facade limiter so existing operational seams stay stable."""
        return _download_manifest_transfer_limiter

    @classmethod
    def for_mapping(cls, mapping, relative_path: str | None = None) -> "FSRomsHandler":
        mapping_path = mapping.relative_path.strip("/")
        selected_path = (relative_path or "").strip("/")
        parent, _, selected_name = selected_path.rpartition("/")
        logical_root = "/".join(part for part in (mapping_path, parent) if part)
        mapped_root = resolve_directory(mapping.storage_root, logical_root)
        descriptor = _create_external_descriptor(
            mapping.storage_root_id, mapped_root, mapping_id=mapping.id
        )
        handler = cls(descriptor)
        handler._inventory_mapping_id = mapping.id
        handler._inventory_revision = getattr(mapping, "version", 0)
        handler._inventory_prefix = parent
        handler._logical_root = logical_root
        handler._selected_rom_name = selected_name or None
        return handler

    def open_rom_read(self, relative_path: str):
        return self.open_access(StorageOperation.READ, relative_path)

    def open_rom_hash(self, relative_path: str):
        return self.open_access(StorageOperation.HASH, relative_path)

    def source_directory_identity(self, relative_path: str) -> dict[str, int] | None:
        """Return one mapped directory fact without widening scan authority."""
        if self._inventory_mapping_id is None:
            return None
        storage = self.storage
        if not isinstance(storage, ExternalStorageDescriptor):
            return None
        try:
            with self.open_access(StorageOperation.STAT, relative_path) as source:
                metadata = source.stat()
        except (OSError, StorageResolutionError):
            return None
        if not stat.S_ISDIR(metadata.st_mode):
            return None
        return {
            "storage_root_id": storage.root_id,
            "device": metadata.st_dev,
            "inode": metadata.st_ino,
        }

    async def read_ps3_param_sfo(
        self, *, rom_fs_path: str, rom_fs_name: str
    ) -> bytes | None:
        """Read one bounded PARAM.SFO through the current read capability.

        The logical catalog path is converted back to this handler's authorized
        root, so mapped scans cannot use the evidence read to escape a mapping.
        """
        logical_path = PurePosixPath(rom_fs_path, rom_fs_name, "PS3_GAME", "PARAM.SFO")
        if logical_path.is_absolute() or ".." in logical_path.parts:
            return None
        root = PurePosixPath(self._logical_root)
        try:
            relative_path = (
                logical_path.relative_to(root).as_posix()
                if root.parts
                else logical_path.as_posix()
            )
        except ValueError:
            return None
        try:
            with self.open_rom_read(relative_path) as capability:
                with capability.binary_file() as source:
                    return source.read(64 * 1024 + 1)
        except MissingStorageTargetError:
            return None

    @staticmethod
    def open_mapped_scan(context: "MappingReadContext", relative_path: str = ""):
        return context.open(StorageOperation.SCAN, relative_path)

    @staticmethod
    def open_mapped_read(context: "MappingReadContext", relative_path: str):
        return context.open(StorageOperation.READ, relative_path)

    @staticmethod
    def open_mapped_hash(context: "MappingReadContext", relative_path: str):
        return context.open(StorageOperation.HASH, relative_path)

    @staticmethod
    def calculate_mapped_hashes(
        context: "MappingReadContext", relative_path: str
    ) -> FileHash:
        """Hash one mapping revision through a single operation-bound handle."""
        crc_c = 0
        md5_h = hashlib.md5(usedforsecurity=False)
        sha1_h = hashlib.sha1(usedforsecurity=False)

        def update(chunk: bytes) -> None:
            nonlocal crc_c
            context.boundary()
            crc_c = binascii.crc32(chunk, crc_c)
            md5_h.update(chunk)
            sha1_h.update(chunk)

        with context.open(StorageOperation.HASH, relative_path) as capability:
            descriptor = os.dup(capability.fileno())
            try:
                with os.fdopen(descriptor, "rb", closefd=True) as source:
                    if relative_path.lower().endswith(".zip"):
                        try:
                            with zipfile.ZipFile(source) as archive:
                                members = [
                                    m for m in archive.infolist() if not m.is_dir()
                                ]
                                if not members:
                                    raise ArchiveReadError("archive has no files")
                                largest = max(members, key=lambda m: m.file_size)
                                with archive.open(largest) as member:
                                    while chunk := member.read(1024 * 1024):
                                        update(chunk)
                        except (OSError, RuntimeError, zipfile.BadZipFile) as error:
                            raise ArchiveReadError(
                                "archive could not be read"
                            ) from error
                    else:
                        while chunk := source.read(1024 * 1024):
                            update(chunk)
            finally:
                context.boundary()
        return _make_file_hash(crc_c, md5_h, sha1_h)

    def get_roms_fs_structure(self, fs_slug: str) -> str:
        if self._logical_root:
            return ""
        cnfg = cm.get_config()
        resolved_slug = resolve_filesystem_slug(
            fs_slug,
            lambda slug: Path(
                self.base_path,
                self._build_roms_fs_structure(slug, cnfg),
            ).exists(),
        )
        return self._build_roms_fs_structure(resolved_slug, cnfg)

    def get_logical_roms_fs_structure(self, fs_slug: str) -> str:
        return self._logical_root or self.get_roms_fs_structure(fs_slug)

    @staticmethod
    def _build_roms_fs_structure(fs_slug: str, cnfg) -> str:
        return (
            f"{fs_slug}/{cnfg.ROMS_FOLDER_NAME}"
            if cnfg.has_structure_path_b
            else f"{cnfg.ROMS_FOLDER_NAME}/{fs_slug}"
        )

    def parse_tags(self, fs_name: str) -> ParsedTags:
        return parse_tags(
            fs_name,
            REGIONS_BY_SHORTCODE,
            REGIONS_NAME_KEYS,
            LANGUAGES_BY_SHORTCODE,
            LANGUAGES_NAME_KEYS,
        )

    def exclude_multi_roms(self, roms: list[str]) -> list[str]:
        return exclude_multi_roms(roms, cm.get_config().EXCLUDED_MULTI_FILES)

    def _build_rom_file(
        self,
        rom: Rom,
        rom_path: Path,
        file_name: str,
        file_hash: FileHash,
        file_size_bytes: int | None = None,
        last_modified: float | None = None,
        archive_members: list[dict[str, Any]] | None = None,
    ) -> RomFile:
        return build_rom_file(
            self,
            rom,
            rom_path,
            file_name,
            file_hash,
            file_size_bytes,
            last_modified,
            archive_members,
        )

    async def get_rom_files(
        self,
        rom: Rom,
        calculate_hashes: bool = True,
        grouped_source_files: list[str] | None = None,
    ) -> ParsedRomFiles:
        if grouped_source_files:
            grouped = [
                await get_rom_files(
                    self,
                    rom,
                    calculate_hashes,
                    ARCHIVE_READERS,
                    source_name=source_name,
                )
                for source_name in grouped_source_files
            ]

            def combined_digest(attribute: str, algorithm: str) -> str:
                digests = [getattr(part, attribute) for part in grouped]
                if not all(digests):
                    return ""
                digest = hashlib.new(algorithm)
                for value in digests:
                    digest.update(bytes.fromhex(value))
                return digest.hexdigest()

            return ParsedRomFiles(
                rom_files=[file for part in grouped for file in part.rom_files],
                crc_hash="",
                md5_hash=combined_digest("md5_hash", "md5"),
                sha1_hash=combined_digest("sha1_hash", "sha1"),
                ra_hash="",
            )
        return await get_rom_files(self, rom, calculate_hashes, ARCHIVE_READERS)

    def _calculate_rom_hashes(
        self,
        file_path: Path,
        rom_crc_c: int = 0,
        rom_md5_h: Any = None,
        rom_sha1_h: Any = None,
    ) -> tuple[int, int, Any, Any, Any, Any]:
        return calculate_rom_hashes(self, file_path, rom_crc_c, rom_md5_h, rom_sha1_h)

    async def count_roms(self, platform: Platform) -> int:
        """Return the number of filesystem roms for a platform without
        materializing FSRom objects.
        """
        try:
            rel_roms_path = self.get_roms_fs_structure(platform.fs_slug)
            fs_single_roms = await self.list_files(path=rel_roms_path)
            fs_multi_roms = await self.list_directories(path=rel_roms_path)
        except FileNotFoundError as e:
            raise RomsNotFoundException(platform=platform.fs_slug) from e

        flat, nested = filter_catalog_scan_candidates(
            self, platform, fs_single_roms, fs_multi_roms
        )
        return len(group_dreamcast_disc_archives(platform.slug, flat)) + len(nested)

    async def get_roms(self, platform: Platform) -> list[FSRom]:
        """Return all filesystem ROMs for a platform."""
        try:
            rel_roms_path = self.get_roms_fs_structure(
                platform.fs_slug
            )  # Relative path to roms

            fs_single_roms = await self.list_files(path=rel_roms_path)
            fs_multi_roms = await self.list_directories(path=rel_roms_path)
        except FileNotFoundError as e:
            raise RomsNotFoundException(platform=platform.fs_slug) from e

        if self._selected_rom_name is not None:
            fs_single_roms = [
                name for name in fs_single_roms if name == self._selected_rom_name
            ]
            fs_multi_roms = [
                name for name in fs_multi_roms if name == self._selected_rom_name
            ]

        fs_single_roms, fs_multi_roms = filter_catalog_scan_candidates(
            self, platform, fs_single_roms, fs_multi_roms
        )

        fs_roms: list[dict] = group_dreamcast_disc_archives(
            platform.slug, fs_single_roms
        ) + [{"fs_name": rom, "flat": False, "nested": True} for rom in fs_multi_roms]

        entries: list[FSRom] = []
        for rom in fs_roms:
            entry = FSRom(
                fs_name=rom["fs_name"],
                flat=rom["flat"],
                nested=rom["nested"],
                files=[],
                crc_hash="",
                md5_hash="",
                sha1_hash="",
                ra_hash="",
            )
            sources = rom.get("grouped_source_files")
            if isinstance(sources, list) and all(
                isinstance(source, str) for source in sources
            ):
                entry["grouped_source_files"] = sources
            if entry["nested"]:
                identity = self.source_directory_identity(
                    "/".join(part for part in (rel_roms_path, entry["fs_name"]) if part)
                )
                if identity is not None:
                    entry["source_directory_identity"] = identity
            entries.append(entry)
        return sorted(entries, key=lambda rom: rom["fs_name"])

    async def rename_fs_rom(self, old_name: str, new_name: str, fs_path: str) -> None:
        if new_name != old_name:
            file_path = f"{fs_path}/{new_name}"
            if await self.file_exists(file_path=file_path):
                raise RomAlreadyExistsException(new_name)

            await self.move_file_or_folder(
                f"{fs_path}/{old_name}", f"{fs_path}/{new_name}"
            )

    def get_pico8_cover_url(
        self, platform_slug: str, fs_name: str, fs_path: str
    ) -> str | None:
        """Return a ``file://`` URL for a PICO-8 cartridge label, or ``None``.

        PICO-8 ``.p8.png`` files are valid PNG images whose visual content *is*
        the cartridge label/cover art.  When such a ROM is found we can use the
        file itself as the cover instead of fetching one from an external source.
        """
        if platform_slug == UPS.PICO and fs_name.lower().endswith(
            PICO8_CARTRIDGE_EXTENSION
        ):
            self.validate_path(f"{fs_path}/{fs_name}")
            return f"file://{fs_path}/{fs_name}"
        return None
