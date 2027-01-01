"""Value types and decisions shared by legacy migration operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from models.rom import Rom, RomFile

if TYPE_CHECKING:
    from handler.storage.legacy_migration import LegacyImpactProblem

LEGACY_DETECTION_TTL_HOURS = 24
_IMPACT_CODES = {
    "active_mapping_conflict",
    "canonical_layout_empty",
    "canonical_layout_missing",
    "entry_budget",
    "inactive_storage_root",
    "mapping_overlap",
    "multiple_canonical_layouts",
    "storage_root_unreachable",
    "time_budget",
    "unreadable_directory",
    "unreadable_entry",
    "unsafe_catalog_identity",
    "unsafe_entry",
    "unsafe_platform_identity",
    "unsupported_entry",
    "ambiguous_catalog_identity",
}


@dataclass(frozen=True, slots=True)
class LegacyMigrationOutcome:
    state: str
    migration_id: int
    migration_version: int
    mapping_id: int
    mapping_version: int
    platform_id: int
    storage_root_id: int
    reconnected_catalog_count: int
    unmatched_catalog_count: int
    source_immutable: bool = True
    legacy_fallback_enabled: bool = False


@dataclass(frozen=True, slots=True)
class LegacyRollbackStatus:
    migration_id: int
    migration_version: int
    platform_id: int
    mapping_id: int
    mapping_version: int
    state: str
    rollback_eligible: bool
    first_used: bool
    first_use_operation: str | None
    expires_at: datetime
    expired: bool
    source_immutable: bool = True
    legacy_fallback_enabled: bool = False


@dataclass(frozen=True, slots=True)
class _LegacyCatalogSelection:
    rom_ids: frozenset[int]
    rom_file_ids: frozenset[int]
    unmatched_rom_count: int
    problems: tuple[LegacyImpactProblem, ...]
    persisted_identity_digests: tuple[str, ...] = field(repr=False)
    roms: tuple[Rom, ...] = field(repr=False)
    rom_files: tuple[RomFile, ...] = field(repr=False)


@dataclass(frozen=True, slots=True)
class LegacyDetectionContext:
    platform_id: int
    storage_root_id: int
    fs_slug: str
    container_path: str
    root_active: bool
    observed_mapping_id: int | None
    observed_mapping_version: int | None


class LegacyDetectionResultError(Exception):
    def __init__(
        self,
        code: str,
        *,
        result_id: int | None = None,
        platform_id: int | None = None,
        current_version: int | None = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.result_id = result_id
        self.platform_id = platform_id
        self.current_version = current_version


class LegacyRollbackError(Exception):
    def __init__(
        self,
        code: str,
        *,
        migration_id: int | None = None,
        platform_id: int | None = None,
        current_version: int | None = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.migration_id = migration_id
        self.platform_id = platform_id
        self.current_version = current_version
