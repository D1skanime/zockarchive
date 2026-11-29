import asyncio
import binascii
import hashlib
import os
import stat
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, NotRequired, TypedDict

from PIL import Image, UnidentifiedImageError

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

from .base_handler import (
    LANGUAGES_BY_SHORTCODE,
    LANGUAGES_NAME_KEYS,
    REGIONS_BY_SHORTCODE,
    REGIONS_NAME_KEYS,
    ExternalFSHandler,
)
from .catalog_scan_exclusions import filter_catalog_scan_candidates
from .download_manifest_paths import (
    download_manifest_destination,
    manifest_member_source_path_for_root,
)
from .folder_download import build_folder_download_component
from .pc_scan_inventory import (
    InventoryIncomplete,
    async_collect_folder_inventory,
    classify_components,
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
from .storage_access import directory_signature
from .storage_policy import (
    ExternalStorageDescriptor,
    StorageOperation,
    _create_external_descriptor,
)
from .storage_resolver import resolve_directory

if TYPE_CHECKING:
    from handler.storage.read_context import MappingReadContext


PICO8_CARTRIDGE_EXTENSION = ".p8.png"
PC_LOCAL_IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".webp"})
PC_LOCAL_IMAGE_FORMATS = {
    "PNG": "png",
    "JPEG": "jpg",
    "WEBP": "webp",
}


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


@dataclass(frozen=True)
class DownloadManifestMemberEvidence:
    """Captured, path-free evidence for one immutable download member."""

    destination: str
    size_bytes: int
    sha256: str
    snapshot: str
    mtime_ns: int
    device: int | None
    inode: int | None


class DownloadManifestTransferState(StrEnum):
    READY = "ready"
    SOURCE_CHANGED = "source_changed"


@dataclass
class DownloadManifestTransferLease:
    """Own a verified source descriptor and its transfer slot until streaming ends."""

    size_bytes: int
    snapshot: str
    _source: Any
    _limiter: ConcurrencyLimiter
    _closed: bool = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._source.close()
        finally:
            self._limiter.release()

    def iter_chunks(self, start: int, length: int) -> Iterator[bytes]:
        if type(start) is not int or type(length) is not int:
            raise ValueError("Download range bounds must be integers")
        if start < 0 or length < 0 or start > self.size_bytes:
            raise ValueError("Download range bounds are invalid")
        if length > self.size_bytes - start:
            raise ValueError("Download range exceeds verified source size")

        remaining = length
        os.lseek(self._source.fileno(), start, os.SEEK_SET)
        try:
            while remaining:
                chunk = os.read(self._source.fileno(), min(1024 * 1024, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk
        finally:
            self.close()


@dataclass(frozen=True)
class DownloadManifestTransferResult:
    state: DownloadManifestTransferState
    lease: DownloadManifestTransferLease | None = None


_download_manifest_transfer_limiter = ConcurrencyLimiter(
    DOWNLOAD_MANIFEST_TRANSFER_MAX_CONCURRENCY
)


def _download_manifest_snapshot(
    public_id: str, destination: str, size_bytes: int, sha256: str
) -> str:
    """Build the versioned strong validator from immutable captured evidence."""
    canonical = b"\0".join(
        (
            b"romm-manifest-v1",
            public_id.encode(),
            destination.encode(),
            str(size_bytes).encode(),
            sha256.encode(),
        )
    )
    return f'"{hashlib.sha256(canonical).hexdigest()}"'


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
        return (
            PurePosixPath(member.relative_path).suffix.lower()
            in PC_LOCAL_IMAGE_EXTENSIONS
        )

    def read_pc_component_image(
        self, rom: Rom, member: RomComponentManifestMember
    ) -> tuple[bytes, str]:
        """Read and validate one direct manifest image without modifying its source."""
        if not self.is_pc_component_image(member):
            raise ValueError("PC local media must be a direct PNG, JPEG, or WebP file")
        relative_path = PurePosixPath(member.relative_path)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ValueError("PC local media path is invalid")

        source_path = f"{rom.fs_path}/{rom.fs_name}/{relative_path.as_posix()}"
        with self.open_rom_read(source_path) as source:
            content = source.read()
        if hashlib.sha256(content).hexdigest() != member.sha256:
            raise ValueError("PC local media source changed since the last scan")

        try:
            with Image.open(BytesIO(content)) as image:
                image.verify()
                image_type = PC_LOCAL_IMAGE_FORMATS.get(image.format or "")
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise ValueError("PC local media is not a decodable image") from exc
        if image_type is None:
            raise ValueError("PC local media is not a PNG, JPEG, or WebP image")
        return content, image_type

    def pc_component_member_path(
        self, rom: Rom, member: RomComponentManifestMember
    ) -> str:
        return manifest_member_source_path_for_root(self._logical_root, rom, member)

    def capture_download_manifest_member(
        self, rom: Rom, member: RomComponentManifestMember, public_id: str
    ) -> DownloadManifestMemberEvidence:
        """Fully verify one persisted source member through a HASH capability."""
        destination = download_manifest_destination(rom, member)
        try:
            source_path = self.pc_component_member_path(rom, member)
            with self.open_rom_hash(source_path) as source:
                before = os.fstat(source.fileno())
                if not stat.S_ISREG(before.st_mode):
                    raise ValueError("PC component manifest source is unavailable")
                sha256 = source.hash("sha256").lower()
                after = os.fstat(source.fileno())
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("PC component manifest source is unavailable") from exc

        indicators = (before.st_size, before.st_mtime_ns, before.st_dev, before.st_ino)
        if indicators != (after.st_size, after.st_mtime_ns, after.st_dev, after.st_ino):
            raise ValueError("PC component manifest source changed")
        if before.st_size != member.size_bytes or sha256 != member.sha256.lower():
            raise ValueError("PC component manifest source changed")
        return DownloadManifestMemberEvidence(
            destination=destination,
            size_bytes=before.st_size,
            sha256=sha256,
            snapshot=_download_manifest_snapshot(
                public_id, destination, before.st_size, sha256
            ),
            mtime_ns=before.st_mtime_ns,
            device=before.st_dev if hasattr(before, "st_dev") else None,
            inode=before.st_ino if hasattr(before, "st_ino") else None,
        )

    def _open_verified_download_manifest_member_source(
        self, rom: Rom, persisted_member: DownloadManifestMember
    ) -> tuple[Any, int, str]:
        """Open a descriptor after checking its captured structural identity."""
        source = None
        try:
            member = persisted_member.manifest_member
            destination = download_manifest_destination(rom, member)
            source_path = self.pc_component_member_path(rom, member)
            source = self.open_rom_read(source_path)
            before = os.fstat(source.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("PC component manifest source is unavailable")
            after = os.fstat(source.fileno())

            before_indicators = (
                before.st_size,
                before.st_mtime_ns,
                before.st_dev,
                before.st_ino,
            )
            after_indicators = (
                after.st_size,
                after.st_mtime_ns,
                after.st_dev,
                after.st_ino,
            )
            snapshot = _download_manifest_snapshot(
                persisted_member.public_id,
                destination,
                persisted_member.size_bytes,
                persisted_member.sha256.lower(),
            )
            if (
                before_indicators != after_indicators
                or destination != persisted_member.destination
                or before.st_size != persisted_member.size_bytes
                or snapshot != persisted_member.snapshot
                or before.st_mtime_ns != persisted_member.mtime_ns
                or persisted_member.device is None
                or before.st_dev != persisted_member.device
                or persisted_member.inode is None
                or before.st_ino != persisted_member.inode
            ):
                raise ValueError("PC component manifest source changed")
            return source, before.st_size, persisted_member.snapshot
        except Exception:
            if source is not None:
                source.close()
            raise

    async def open_verified_download_manifest_member(
        self, rom: Rom, persisted_member: DownloadManifestMember
    ) -> DownloadManifestTransferResult:
        """Open one structurally unchanged descriptor for direct streaming."""
        await _download_manifest_transfer_limiter.acquire()
        source = None
        lease_transferred = False
        verification = asyncio.create_task(
            asyncio.to_thread(
                self._open_verified_download_manifest_member_source,
                rom,
                persisted_member,
            )
        )
        try:
            source, size_bytes, snapshot = await asyncio.shield(verification)
            lease = DownloadManifestTransferLease(
                size_bytes=size_bytes,
                snapshot=snapshot,
                _source=source,
                _limiter=_download_manifest_transfer_limiter,
            )
            lease_transferred = True
            return DownloadManifestTransferResult(
                state=DownloadManifestTransferState.READY,
                lease=lease,
            )
        except asyncio.CancelledError:
            try:
                source, _, _ = await verification
            except Exception:
                source = None
            else:
                source.close()
                source = None
            raise
        except Exception:
            return DownloadManifestTransferResult(
                state=DownloadManifestTransferState.SOURCE_CHANGED
            )
        finally:
            if not lease_transferred:
                try:
                    if source is not None:
                        source.close()
                finally:
                    _download_manifest_transfer_limiter.release()

    def light_revalidate_download_manifest_member(
        self,
        rom: Rom,
        member: RomComponentManifestMember,
        evidence: DownloadManifestMemberEvidence | Any,
    ) -> str:
        """Compare current cheap indicators only, without rehashing content."""
        try:
            source_path = self.pc_component_member_path(rom, member)
            with self.open_access(StorageOperation.STAT, source_path) as source:
                current = source.stat()
        except Exception:
            return "SOURCE_CHANGED"
        if (
            current.st_size != evidence.size_bytes
            or current.st_mtime_ns != evidence.mtime_ns
        ):
            return "SOURCE_CHANGED"
        if evidence.device is not None and current.st_dev != evidence.device:
            return "SOURCE_CHANGED"
        if evidence.inode is not None and current.st_ino != evidence.inode:
            return "SOURCE_CHANGED"
        return "UNCHANGED_BY_LIGHT_CHECK"

    def _pc_game_path(self, rom: Rom) -> str:
        if self._logical_root and rom.fs_path == self._logical_root:
            return rom.fs_name
        return "/".join(part for part in (rom.fs_path, rom.fs_name) if part)

    def _pc_inventory_access(self, operation: StorageOperation, relative_path: str):
        if self._inventory_mapping_id is not None:
            from handler.storage.read_context import MappingReadContext

            context = MappingReadContext(
                self._inventory_mapping_id, self._inventory_revision
            )
            relative_path = "/".join(
                part for part in (self._inventory_prefix, relative_path) if part
            )
            return context.open(operation, relative_path)
        return self.open_access(operation, relative_path)

    async def get_folder_inventory(self, rom: Rom) -> InventoryEvidence:
        """Collect bounded evidence before any folder becomes downloadable."""
        return await async_collect_folder_inventory(
            self._pc_inventory_access, self._pc_game_path(rom)
        )

    get_pc_inventory = get_folder_inventory

    async def get_folder_download_component(
        self, rom: Rom, inventory: InventoryEvidence | None = None
    ) -> RomComponent:
        return await build_folder_download_component(self, rom, inventory)

    async def get_pc_components(
        self, rom: Rom, inventory: InventoryEvidence | None = None
    ) -> list[RomComponent]:
        """Build manifests only from a complete shared inventory."""
        evidence = (
            inventory if inventory is not None else await self.get_folder_inventory(rom)
        )
        groups = classify_components(evidence)
        rom_path = self._pc_game_path(rom)

        def build():
            from handler.scan_operation_worker import check_worker_boundary

            components: list[RomComponent] = []
            for group in groups:
                members: list[RomComponentManifestMember] = []
                for entry in group.members:
                    check_worker_boundary()
                    file_path = f"{rom_path}/{entry.relative_path}"
                    with self._pc_inventory_access(
                        StorageOperation.HASH, file_path
                    ) as source:
                        before = os.fstat(source.fileno())
                        if (
                            before.st_size,
                            before.st_mtime_ns,
                            before.st_ctime_ns,
                            before.st_dev,
                            before.st_ino,
                        ) != (
                            entry.size,
                            entry.mtime_ns,
                            entry.ctime_ns,
                            entry.device,
                            entry.inode,
                        ):
                            raise InventoryIncomplete("unstable_file")
                        sha256 = source.hash("sha256")
                        if directory_signature(before) != directory_signature(
                            os.fstat(source.fileno())
                        ):
                            raise InventoryIncomplete("unstable_file")
                    members.append(
                        RomComponentManifestMember(
                            relative_path=entry.relative_path,
                            size_bytes=entry.size,
                            sha256=sha256,
                        )
                    )
                components.append(
                    RomComponent(
                        relative_path=group.relative_path,
                        kind=group.kind,
                        manifest_members=members,
                    )
                )
            return components

        return await asyncio.to_thread(build)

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
