# mypy: disable-error-code=misc
from .roms_core import RomCoreMixin
from .roms_files_media import RomFileMediaMixin
from .roms_files_sync import RomFileSyncMixin
from .roms_mutations import RomMutationMixin
from .roms_query_filters import RomQueryFiltersMixin
from .roms_query_indexes import RomQueryIndexesMixin
from .roms_query_results import RomQueryResultsMixin
from .roms_query_search import RomQuerySearchMixin
from .roms_shared import (
    ROM_FILTERS_CACHE_VERSION_KEY,
    DBBaseHandler,
    ParentCoverMutationMixin,
    PcComponentMediaMutationMixin,
    ReconciledSteamOwnedMediaInventory,
    RomComponentMediaMutationMixin,
    RomComponentMutationMixin,
    RomComponentNoteMutationMixin,
    RomComponentProviderMediaMixin,
    RomMediaCleanupMixin,
    RomMediaMutationMixin,
    RomMediaPlacementMixin,
    RomMediaSteamMixin,
    SteamOwnedMediaInventoryItem,
    SyncedRomComponents,
    SyncedRomFiles,
    _filter_values_cache_keys_key,
    _filter_values_cache_version,
    _filter_values_redis_key,
    _store_versioned_cache,
    normalize_catalog_logical_path,
)

__all__ = [
    "DBRomsHandler",
    "ReconciledSteamOwnedMediaInventory",
    "SyncedRomComponents",
    "SyncedRomFiles",
    "SteamOwnedMediaInventoryItem",
    "ROM_FILTERS_CACHE_VERSION_KEY",
    "_filter_values_cache_keys_key",
    "_filter_values_cache_version",
    "_filter_values_redis_key",
    "_store_versioned_cache",
    "normalize_catalog_logical_path",
]


class DBRomsHandler(
    RomCoreMixin,
    RomQuerySearchMixin,
    RomQueryFiltersMixin,
    RomQueryResultsMixin,
    RomQueryIndexesMixin,
    RomMutationMixin,
    RomFileSyncMixin,
    RomFileMediaMixin,
    ParentCoverMutationMixin,
    PcComponentMediaMutationMixin,
    RomMediaMutationMixin,
    RomMediaPlacementMixin,
    RomMediaSteamMixin,
    RomMediaCleanupMixin,
    RomComponentMutationMixin,
    RomComponentMediaMutationMixin,
    RomComponentProviderMediaMixin,
    RomComponentNoteMutationMixin,
    DBBaseHandler,
):
    """Public ROM persistence facade composed from focused responsibilities."""
