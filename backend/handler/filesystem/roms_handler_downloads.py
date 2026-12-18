"""Manifest and folder-download operations for mapped filesystem ROMs.

This mixin keeps the streaming manifest boundary separate from catalogue scans.
It deliberately exposes no immutable generation for regular mapped storage: the
persisted block index is the logical download version and changed source blocks
are rejected by the transfer layer.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from config import DOWNLOAD_MANIFEST_TRANSFER_MAX_CONCURRENCY
from handler.scan_inventory_contracts import InventoryEvidence
from models.download_manifest import DownloadManifestMember
from models.rom import Rom, RomComponent, RomComponentManifestMember
from utils.rate_limiter import ConcurrencyLimiter

from .download_manifest_evidence import capture_download_source_version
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
from .storage_policy import StorageOperation

_download_manifest_transfer_limiter = ConcurrencyLimiter(
    DOWNLOAD_MANIFEST_TRANSFER_MAX_CONCURRENCY
)


class RomsDownloadManifestMixin:
    """Provide deterministic download-manifest work through handler accessors."""

    if TYPE_CHECKING:

        def __getattr__(self, name: str) -> Any: ...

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

    def capture_download_source_version(
        self, rom: Rom, member: RomComponentManifestMember
    ) -> DownloadManifestMemberEvidence:
        """Read one mapped source once for reusable version evidence."""
        return capture_download_source_version(
            rom,
            member,
            source_path_for_member=self.pc_component_member_path,
            open_rom_hash=self.open_rom_hash,
            immutable_generation_for_member=self.immutable_download_generation,
        )

    def immutable_download_generation(
        self, _rom: Rom, _member: RomComponentManifestMember
    ) -> str | None:
        """Return no generation until mapped storage can reopen one durably."""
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
        self,
        rom: Rom,
        persisted_member: DownloadManifestMember,
        invalidate_representation: Callable[[], None],
    ) -> DownloadManifestTransferResult:
        return await open_verified_download_manifest_member(
            rom,
            persisted_member,
            open_source=self._open_verified_download_manifest_member_source,
            limiter=self._manifest_transfer_limiter,
            invalidate_representation=invalidate_representation,
        )

    async def open_verified_archive_manifest_member(
        self,
        rom: Rom,
        persisted_member: DownloadManifestMember,
        invalidate_representation: Callable[[], None],
    ) -> ArchiveManifestTransferResult:
        """Open one deterministic archive interval through the mapped boundary."""
        return await open_verified_archive_manifest_member(
            rom,
            persisted_member,
            open_source=self._open_verified_download_manifest_member_source,
            limiter=self._manifest_transfer_limiter,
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
        self,
        rom: Rom,
        inventory: InventoryEvidence | None = None,
        reusable_hashes: dict[tuple[str, str], str] | None = None,
    ) -> list[RomComponent]:
        return await get_pc_components(
            rom,
            inventory,
            get_inventory=self.get_folder_inventory,
            inventory_access=self._pc_inventory_access,
            game_path=self._pc_game_path(rom),
            reusable_hashes=reusable_hashes,
        )
