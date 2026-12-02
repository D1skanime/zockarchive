import binascii
import hashlib
import os
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, NotRequired, TypedDict

from config import DOWNLOAD_MANIFEST_TRANSFER_MAX_CONCURRENCY
from config.config_manager import config_manager as cm
from exceptions.fs_exceptions import (
    RomAlreadyExistsException,
    RomsNotFoundException,
)
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.scan_inventory_contracts import InventoryEvidence
from models.download_manifest import DownloadManifestMember
from models.platform import Platform
from models.rom import (
    Rom,
    RomComponent,
    RomComponentManifestMember,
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
from utils.rate_limiter import ConcurrencyLimiter

from . import download_manifest_transfer as _download_manifest_transfer
from . import rom_category as _rom_category
from .base_handler import (
    LANGUAGES_BY_SHORTCODE,
    LANGUAGES_NAME_KEYS,
    REGIONS_BY_SHORTCODE,
    REGIONS_NAME_KEYS,
    ExternalFSHandler,
)
from .catalog_scan_exclusions import filter_catalog_scan_candidates
from .download_manifest_transfer import (
    ArchiveManifestTransferResult,
    DownloadManifestMemberEvidence,
    DownloadManifestTransferResult,
    capture_download_manifest_member,
    light_revalidate_download_manifest_member,
    open_verified_archive_manifest_member,
    open_verified_download_manifest_member,
    open_verified_download_manifest_member_source,
)
from .pc_rom_operations import (
    get_folder_download_component,
    get_folder_inventory,
    get_pc_components,
    is_pc_component_image,
    pc_component_member_path,
    pc_game_path,
    pc_inventory_access,
    read_pc_component_image,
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
from .storage_policy import (
    ExternalStorageDescriptor,
    StorageOperation,
    _create_external_descriptor,
)
from .storage_resolver import resolve_directory

# Preserve the import surface of this former single module.  These aliases keep
# callers and monkeypatch seams on the facade while the implementation lives in
# focused leaf modules.
DownloadManifestTransferLease = (
    _download_manifest_transfer.DownloadManifestTransferLease
)
DownloadManifestTransferState = (
    _download_manifest_transfer.DownloadManifestTransferState
)
category_matches = _rom_category.category_matches

if TYPE_CHECKING:
    from handler.storage.read_context import MappingReadContext


PICO8_CARTRIDGE_EXTENSION = ".p8.png"


class FSRom(TypedDict):
    scan_relative_path: NotRequired[str]
    logical_fs_path: NotRequired[str]
    fs_name: str
    flat: bool
    nested: bool
    files: list[RomFile]
    crc_hash: str
    md5_hash: str
    sha1_hash: str
    ra_hash: str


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

_download_manifest_transfer_limiter = ConcurrencyLimiter(
    DOWNLOAD_MANIFEST_TRANSFER_MAX_CONCURRENCY
)


class FSRomsHandler(ExternalFSHandler):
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

    @staticmethod
    def is_pc_component_image(member: RomComponentManifestMember) -> bool:
        return is_pc_component_image(member)

    def read_pc_component_image(
        self, rom: Rom, member: RomComponentManifestMember
    ) -> tuple[bytes, str]:
        return read_pc_component_image(rom, member, open_rom_read=self.open_rom_read)

    def pc_component_member_path(
        self, rom: Rom, member: RomComponentManifestMember
    ) -> str:
        return pc_component_member_path(self._logical_root, rom, member)

    def capture_download_manifest_member(
        self, rom: Rom, member: RomComponentManifestMember, public_id: str
    ) -> DownloadManifestMemberEvidence:
        return capture_download_manifest_member(
            rom,
            member,
            public_id,
            source_path_for_member=self.pc_component_member_path,
            open_rom_hash=self.open_rom_hash,
            immutable_generation_for_member=self.immutable_download_generation,
        )

    def immutable_download_generation(
        self, _rom: Rom, _member: RomComponentManifestMember
    ) -> str | None:
        """Return no generation until this mapped filesystem can reopen one.

        A regular mapped filesystem descriptor is mutable storage, even when its
        size, inode and timestamp have not changed.  It cannot issue a durable
        snapshot handle, so deterministic Range ZIP delivery must fail closed.
        """
        return None

    def _open_verified_download_manifest_member_source(
        self, rom: Rom, persisted_member: DownloadManifestMember
    ) -> tuple[Any, int, str]:
        return open_verified_download_manifest_member_source(
            rom,
            persisted_member,
            source_path_for_member=self.pc_component_member_path,
            open_rom_read=self.open_rom_read,
        )

    async def open_verified_download_manifest_member(
        self, rom: Rom, persisted_member: DownloadManifestMember
    ) -> DownloadManifestTransferResult:
        return await open_verified_download_manifest_member(
            rom,
            persisted_member,
            open_source=self._open_verified_download_manifest_member_source,
            limiter=_download_manifest_transfer_limiter,
        )

    async def open_verified_archive_manifest_member(
        self,
        rom: Rom,
        persisted_member: DownloadManifestMember,
        invalidate_representation: Callable[[], None],
    ) -> ArchiveManifestTransferResult:
        """Open one deterministic archive interval through the mapped read boundary."""
        return await open_verified_archive_manifest_member(
            rom,
            persisted_member,
            open_source=self._open_verified_download_manifest_member_source,
            limiter=_download_manifest_transfer_limiter,
            invalidate_representation=invalidate_representation,
        )

    def light_revalidate_download_manifest_member(
        self,
        rom: Rom,
        member: RomComponentManifestMember,
        evidence: DownloadManifestMemberEvidence | Any,
    ) -> str:
        return light_revalidate_download_manifest_member(
            rom,
            member,
            evidence,
            source_path_for_member=self.pc_component_member_path,
            open_rom_stat=lambda path: self.open_access(StorageOperation.STAT, path),
        )

    def _pc_game_path(self, rom: Rom) -> str:
        return pc_game_path(self._logical_root, rom)

    def _pc_inventory_access(self, operation: StorageOperation, relative_path: str):
        return pc_inventory_access(
            operation,
            relative_path,
            mapping_id=self._inventory_mapping_id,
            mapping_revision=self._inventory_revision,
            inventory_prefix=self._inventory_prefix,
            open_access=self.open_access,
        )

    async def get_folder_inventory(self, rom: Rom) -> InventoryEvidence:
        return await get_folder_inventory(
            self._pc_inventory_access, self._pc_game_path(rom)
        )

    get_pc_inventory = get_folder_inventory

    async def get_folder_download_component(
        self, rom: Rom, inventory: InventoryEvidence | None = None
    ) -> RomComponent:
        return await get_folder_download_component(self, rom, inventory)

    async def get_pc_components(
        self, rom: Rom, inventory: InventoryEvidence | None = None
    ) -> list[RomComponent]:
        return await get_pc_components(
            rom,
            inventory,
            get_inventory=self.get_folder_inventory,
            inventory_access=self._pc_inventory_access,
            game_path=self._pc_game_path(rom),
        )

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
        self, rom: Rom, calculate_hashes: bool = True
    ) -> ParsedRomFiles:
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
        return len(flat) + len(nested)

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

        fs_roms: list[dict] = [
            {"fs_name": rom, "flat": True, "nested": False} for rom in fs_single_roms
        ] + [{"fs_name": rom, "flat": False, "nested": True} for rom in fs_multi_roms]

        return sorted(
            [
                FSRom(
                    fs_name=rom["fs_name"],
                    flat=rom["flat"],
                    nested=rom["nested"],
                    files=[],
                    crc_hash="",
                    md5_hash="",
                    sha1_hash="",
                    ra_hash="",
                )
                for rom in fs_roms
            ],
            key=lambda rom: rom["fs_name"],
        )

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
