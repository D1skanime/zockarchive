"""Prepare immutable initial state for the single metadata scan lifecycle."""

from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import Any, Callable

from handler.database import db_rom_handler
from handler.filesystem import get_fs_rom_handler
from handler.filesystem.roms_handler import FSRom
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.learning import (
    MetadataLearningRepository,
    ScanDecision,
    ScanDecisionLevel,
    ScanDecisionResolver,
    ScanSourceEvidence,
    original_source_context,
)
from handler.metadata.ps3_title_id import PS3TitleIdEvidence, resolve_ps3_title_id
from handler.scan_types import ScanType
from logger.logger import log
from models.platform import Platform
from models.rom import Rom, RomFile

LOGGER_MODULE_NAME = {"module_name": "scan"}
_SCAN_DECISION_RESOLVER = ScanDecisionResolver()


@dataclass(frozen=True)
class PreparedScanMetadataContext:
    """Stable inputs collected before providers and persistence mutate scan state."""

    rom_attrs: dict[str, Any]
    get_match_files: Callable[[], list[RomFile]]
    ps3_title_id: PS3TitleIdEvidence
    learning_decision: ScanDecision
    quick: Any


def _resolve_learning_decision(
    *, platform: Platform, fs_name: str, fs_name_no_tags: str
) -> ScanDecision:
    """Read manual learning evidence once without making scan progress depend on it."""
    source = ScanSourceEvidence.from_source_context(
        platform_id=platform.id,
        platform_key=platform.slug,
        source_context=original_source_context(fs_name, fs_name_no_tags),
    )
    try:
        decision = _SCAN_DECISION_RESOLVER.resolve(
            repository=MetadataLearningRepository(), source=source
        )
    except Exception:  # noqa: BLE001 - learning must not interrupt a scan
        decision = ScanDecision(
            level=ScanDecisionLevel.OPEN,
            source=source,
            target=None,
            model_version=None,
            index_version=None,
            bounded_candidate_count=0,
            ranked_candidates=(),
            rank_separation=None,
            reasons=("learning_state_unavailable",),
        )
    log.debug(
        "scan learning decision level=%s candidates=%d reasons=%s",
        decision.level,
        decision.bounded_candidate_count,
        ",".join(decision.reasons),
        extra=LOGGER_MODULE_NAME,
    )
    return decision


async def prepare_scan_metadata_context(
    *,
    scan_type: ScanType,
    platform: Platform,
    rom: Rom,
    fs_rom: FSRom,
    newly_added: bool,
    metadata_only: bool,
) -> PreparedScanMetadataContext:
    """Build durable attributes and exact PS3 evidence once per ROM scan."""
    rom_attrs = {
        "id": rom.id,
        "platform_id": platform.id,
        "fs_name": fs_rom["fs_name"],
        "fs_path": rom.fs_path,
        "regions": rom.regions,
        "revision": rom.revision,
        "languages": rom.languages,
        "tags": rom.tags,
        "crc_hash": rom.crc_hash,
        "md5_hash": rom.md5_hash,
        "sha1_hash": rom.sha1_hash,
        "ra_hash": rom.ra_hash,
        "fs_size_bytes": rom.fs_size_bytes,
    }

    from handler.windows_quick_execution import current_windows_quick

    quick = current_windows_quick()
    if len(fs_rom["files"]) > 0 or quick is not None:
        filesize = sum(file.file_size_bytes for file in fs_rom["files"])
        rom_attrs.update(
            {
                "crc_hash": fs_rom["crc_hash"],
                "md5_hash": fs_rom["md5_hash"],
                "sha1_hash": fs_rom["sha1_hash"],
                "ra_hash": fs_rom["ra_hash"],
                "fs_size_bytes": filesize,
            }
        )

    if not newly_added and (scan_type != ScanType.COMPLETE or metadata_only):
        rom_attrs.update(
            {
                "name": rom.name,
                "name_sort_key": rom.name_sort_key,
                "slug": rom.slug,
                "summary": rom.summary,
                "url_cover": rom.url_cover,
                "url_screenshots": rom.url_screenshots,
                "url_manual": rom.url_manual,
                "path_cover_s": rom.path_cover_s,
                "path_cover_l": rom.path_cover_l,
                "path_screenshots": rom.path_screenshots,
                "path_manual": rom.path_manual,
                "igdb_id": rom.igdb_id,
                "moby_id": rom.moby_id,
                "ss_id": rom.ss_id,
                "steam_id": rom.steam_id,
                "sgdb_id": rom.sgdb_id,
                "ra_id": rom.ra_id,
                "launchbox_id": rom.launchbox_id,
                "hasheous_id": rom.hasheous_id,
                "tgdb_id": rom.tgdb_id,
                "gamelist_id": rom.gamelist_id,
                "flashpoint_id": rom.flashpoint_id,
                "hltb_id": rom.hltb_id,
                "libretro_id": rom.libretro_id,
                "igdb_metadata": rom.igdb_metadata,
                "moby_metadata": rom.moby_metadata,
                "ss_metadata": rom.ss_metadata,
                "steam_metadata": rom.steam_metadata,
                "manual_metadata": rom.manual_metadata,
                "ra_metadata": rom.ra_metadata,
                "launchbox_metadata": rom.launchbox_metadata,
                "hasheous_metadata": rom.hasheous_metadata,
                "gamelist_metadata": rom.gamelist_metadata,
                "libretro_metadata": rom.libretro_metadata,
                "flashpoint_metadata": rom.flashpoint_metadata,
                "hltb_metadata": rom.hltb_metadata,
            }
        )

    @functools.cache
    def get_match_files() -> list[RomFile]:
        """Fetch raw per-file path and checksum facts once for provider policies."""
        return fs_rom["files"] or db_rom_handler.rom_files_for_rom_id(rom.id)

    ps3_title_id = PS3TitleIdEvidence(serial=None, conflict=False)
    learning_decision = _resolve_learning_decision(
        platform=platform,
        fs_name=fs_rom["fs_name"],
        fs_name_no_tags=rom.fs_name_no_tags,
    )
    if platform.slug == UPS.PS3 and fs_rom["nested"]:
        sfo_payload = await get_fs_rom_handler().read_ps3_param_sfo(
            rom_fs_path=rom.fs_path,
            rom_fs_name=fs_rom["fs_name"],
        )
        ps3_title_id = resolve_ps3_title_id(sfo_payload, fs_rom["fs_name"])
        if ps3_title_id.conflict:
            from handler.scan_metadata_result import record_auxiliary_warning

            record_auxiliary_warning(
                "ps3_title_id", fs_rom["fs_name"], "title_id_conflict"
            )

    return PreparedScanMetadataContext(
        rom_attrs=rom_attrs,
        get_match_files=get_match_files,
        ps3_title_id=ps3_title_id,
        learning_decision=learning_decision,
        quick=quick,
    )
