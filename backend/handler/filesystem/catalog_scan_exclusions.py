"""Read-side filtering for exact catalog scan exclusions."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from models.catalog_lifecycle import CatalogScanExclusion
from models.platform import Platform


def filter_catalog_scan_candidates(
    handler,
    platform: Platform,
    flat_candidates: list[str],
    nested_candidates: list[str],
) -> tuple[list[str], list[str]]:
    """Remove durable exact exclusions after legacy candidate filters run."""
    from handler.database.roms_handler import normalize_catalog_logical_path

    logical_root = handler.get_roms_fs_structure(platform.fs_slug)
    flat_candidates = handler.exclude_single_files(flat_candidates)
    nested_candidates = handler.exclude_multi_roms(nested_candidates)
    with sync_session() as session:
        exclusions = set(
            session.execute(
                select(
                    CatalogScanExclusion.logical_path,
                    CatalogScanExclusion.nested,
                ).where(CatalogScanExclusion.platform_id == platform.id)
            )
        )

    def retained(candidate: str, nested: bool) -> bool:
        logical_path = normalize_catalog_logical_path(f"{logical_root}/{candidate}")
        return (logical_path, nested) not in exclusions

    return (
        [name for name in flat_candidates if retained(name, False)],
        [name for name in nested_candidates if retained(name, True)],
    )
