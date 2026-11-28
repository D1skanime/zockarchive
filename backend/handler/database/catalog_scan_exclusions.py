"""Persistence boundary and result contract for catalog scan exclusions."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.database.roms_handler import normalize_catalog_logical_path
from models.catalog_lifecycle import CatalogScanExclusion
from models.rom import Rom


@dataclass(frozen=True, slots=True)
class CatalogRemovalOutcome:
    """Committed catalog-removal result, including exact-exclusion status."""

    rom_id: int
    retained_catalog_id: int
    retained_saves: int
    retained_states: int
    retained_play_sessions: int
    cleanup_pending: int
    exact_exclusion_committed: bool


def persist_catalog_scan_exclusion(
    session: Session,
    rom: Rom,
    actor_user_id: int,
) -> bool:
    """Persist the removed ROM identity within the caller's locked transaction."""
    logical_path = normalize_catalog_logical_path(f"{rom.fs_path}/{rom.fs_name}")
    nested = not rom.has_simple_single_file
    exclusion = session.scalar(
        select(CatalogScanExclusion)
        .where(
            CatalogScanExclusion.platform_id == rom.platform_id,
            CatalogScanExclusion.logical_path == logical_path,
            CatalogScanExclusion.nested == nested,
        )
        .with_for_update()
    )
    if exclusion is None:
        session.add(
            CatalogScanExclusion(
                platform_id=rom.platform_id,
                logical_path=logical_path,
                nested=nested,
                created_by_user_id=actor_user_id,
            )
        )
    return True
