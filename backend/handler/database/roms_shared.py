# ruff: noqa: F401
import functools
import hashlib
import json
import re
from collections.abc import Iterable, Sequence
from datetime import datetime, timezone
from typing import Any, NamedTuple

from redis.exceptions import WatchError
from sqlalchemy import (
    Integer,
    String,
    Text,
    and_,
    case,
    cast,
    delete,
    false,
    func,
)
from sqlalchemy import inspect as sa_inspect
from sqlalchemy import (
    literal,
    not_,
    or_,
    select,
    text,
    true,
    union,
    update,
)
from sqlalchemy.orm import (
    Query,
    QueryableAttribute,
    Session,
    joinedload,
    load_only,
    noload,
    selectinload,
    undefer,
)
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.sql.selectable import Select

from config import ROMM_DB_DRIVER
from decorators.database import begin_session
from decorators.owned_io import serialized_owned_write
from handler.database.parent_cover_mutations import ParentCoverMutationMixin
from handler.database.pc_component_media_mutations import (
    PcComponentMediaMutationMixin,
)
from handler.database.roms_components import RomComponentMutationMixin
from handler.database.roms_components_media import RomComponentMediaMutationMixin
from handler.database.roms_components_notes import RomComponentNoteMutationMixin
from handler.database.roms_components_provider_media import (
    RomComponentProviderMediaMixin,
)
from handler.database.roms_media import RomMediaMutationMixin
from handler.database.roms_media_cleanup import RomMediaCleanupMixin
from handler.database.roms_media_placements import RomMediaPlacementMixin
from handler.database.roms_media_steam import (
    ReconciledSteamOwnedMediaInventory,
    RomMediaSteamMixin,
    SteamOwnedMediaInventoryItem,
)
from handler.database.za_roms_loading import with_details, with_simple_details
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.manual_description import set_manual_description
from handler.redis_handler import sync_cache
from models.assets import Save, State
from models.base import compute_file_name_parts
from models.collection import Collection, CollectionRom, SmartCollection
from models.download_manifest import DownloadManifestMember
from models.music import MusicFavoriteTrack, MusicPlaylistTrack
from models.platform import Platform
from models.rom import (
    METADATA_SOURCE_COLUMNS,
    DownloadCategory,
    DownloadMemberClassification,
    DownloadReadiness,
    Rom,
    RomComponent,
    RomComponentKind,
    RomComponentLocalMediaRole,
    RomComponentManifestMember,
    RomComponentMetadata,
    RomComponentOwnedMedia,
    RomFacets,
    RomFile,
    RomFileCategory,
    RomMetadata,
    RomNote,
    RomOwnedMedia,
    RomOwnedMediaSelectionState,
    RomUser,
    SiblingRom,
    TrackMeta,
    compute_name_sort_key,
)
from utils import get_version
from utils.database import (
    LIKE_ESCAPE_CHAR,
    escape_like,
    json_array_contains_all,
    json_array_contains_any,
    json_array_contains_value,
)

from .base_handler import DBBaseHandler

# Re-exported for existing callers that import these from this module rather
# than from handler.database.roms_media, where they are now defined.
EJS_SUPPORTED_PLATFORMS = [
    UPS._3DO,
    UPS.AMIGA,
    UPS.AMIGA_CD,
    UPS.AMIGA_CD32,
    UPS.ARCADE,
    UPS.NEOGEOAES,
    UPS.NEOGEOMVS,
    UPS.ATARI2600,
    UPS.ATARI5200,
    UPS.ATARI7800,
    UPS.C_PLUS_4,
    UPS.CPET,
    UPS.C64,
    UPS.C128,
    UPS.COLECOVISION,
    UPS.JAGUAR,
    UPS.LYNX,
    UPS.DOS,
    UPS.NEO_GEO_POCKET,
    UPS.NEO_GEO_POCKET_COLOR,
    UPS.NES,
    UPS.FAMICOM,
    UPS.FDS,
    UPS.N64,
    UPS.N64DD,
    UPS.NDS,
    UPS.NINTENDO_DSI,
    UPS.GB,
    UPS.GBA,
    UPS.GBC,
    UPS.PC_FX,
    UPS.PHILIPS_CD_I,
    UPS.PSX,
    UPS.PSP,
    UPS.SEGACD,
    UPS.SEGA32,
    UPS.GENESIS,
    UPS.SMS,
    UPS.GAMEGEAR,
    UPS.SATURN,
    UPS.SNES,
    UPS.SFAM,
    UPS.TG16,
    UPS.VIC_20,
    UPS.VIRTUALBOY,
    UPS.WONDERSWAN,
    UPS.WONDERSWAN_COLOR,
]

RUFFLE_SUPPORTED_PLATFORMS = [
    UPS.BROWSER,
]

# Used to remove native full-text SQL operators
FULLTEXT_BOOLEAN_OPERATORS_REGEX = re.compile(r'[+\-~<>()"@*]')

# 3 is the default minimum size in InnoDB
FULLTEXT_MIN_TOKEN_SIZE = 3

# A term reaches the hash columns only when it is hex of exactly a digest
# length, so an ordinary name search builds no hash SQL at all. Hashes are
# stored lowercase, which keeps the lookup an indexed equality.
HEX_DIGEST_REGEX = re.compile(r"[0-9a-fA-F]+")

# CRC32 (8), MD5 and RetroAchievements (32), SHA-1 (40).
ROM_HASH_COLUMNS_BY_DIGEST_LENGTH: dict[int, tuple[QueryableAttribute, ...]] = {
    8: (Rom.crc_hash,),
    32: (Rom.md5_hash, Rom.ra_hash),
    40: (Rom.sha1_hash,),
}

# Multi-file games (multi-disc, multi-track) keep their hashes per file, which
# is the hash a user has in hand. `chd_sha1_hash` is the uncompressed disc's
# digest, the one datfiles publish for a CHD.
ROM_FILE_HASH_COLUMNS_BY_DIGEST_LENGTH: dict[int, tuple[QueryableAttribute, ...]] = {
    8: (RomFile.crc_hash,),
    32: (RomFile.md5_hash, RomFile.ra_hash),
    40: (RomFile.sha1_hash, RomFile.chd_sha1_hash),
}

# Filter dropdowns read the narrow `roms_facets` mirror instead of `roms`,
# whose rows carry the raw metadata blobs. Column order matches the unpacking
# in `_collect_filter_values`.
_FILTER_VALUES_SELECT = select(
    RomFacets.genres,
    RomFacets.franchises,
    RomFacets.collections,
    RomFacets.companies,
    RomFacets.game_modes,
    RomFacets.age_ratings,
    RomFacets.player_count,
    RomFacets.regions,
    RomFacets.languages,
    RomFacets.tags,
    RomFacets.platform_id,
    Rom.igdb_metadata,
)

# Cached ROM filter values (genres/franchises/etc.) so it doesn't get
# recomputed on every call to /api/roms
ROM_FILTERS_CACHE_VERSION_KEY = "filter_values:ver"
ROM_FILTERS_CACHE_TTL = 60 * 60 * 24 * 7  # 7 days
ROM_FILTERS_CACHE_SCHEMA_VERSION = get_version().replace(".", "_")

# Columns copied from a scanned (transient) RomFile onto its database row.
ROM_FILE_SCANNED_COLUMNS = (
    "file_name",
    "file_path",
    "file_size_bytes",
    "last_modified",
    "crc_hash",
    "md5_hash",
    "sha1_hash",
    "ra_hash",
    "chd_sha1_hash",
    "archive_members",
    "category",
)

TRACK_META_SCANNED_COLUMNS = (
    "title",
    "artist",
    "album",
    "genre",
    "year",
    "track",
    "disc",
    "duration_seconds",
    "has_embedded_cover",
    "cover_path",
)


@functools.cache
def _nullable_columns(model: type) -> frozenset[str]:
    return frozenset(c.key for c in sa_inspect(model).columns if c.nullable)


def _copy_scanned_columns(
    source: RomFile | TrackMeta,
    target: RomFile | TrackMeta,
    columns: Sequence[str],
    model: type,
    keep_when_unset: frozenset[str] = frozenset(),
) -> None:
    """Copy scanned values onto a row, writing only the columns that changed.

    A column left unset on the scanned row reads as None, and the model default
    only applies on insert, so writing it through would break the NOT NULL
    columns on the update path. `keep_when_unset` extends that protection to
    nullable columns the scanner doesn't own.
    """
    for column in columns:
        value = getattr(source, column)
        if value is None and (
            column in keep_when_unset or column not in _nullable_columns(model)
        ):
            continue
        if getattr(target, column) != value:
            setattr(target, column, value)


class SyncedRomFiles(NamedTuple):
    files: list[RomFile]
    orphaned_cover_paths: list[str]


class SyncedRomComponents(list[RomComponent]):
    def __init__(
        self, components: Sequence[RomComponent], orphaned_owned_paths: list[str]
    ):
        super().__init__(components)
        self.orphaned_owned_paths = orphaned_owned_paths


def _rom_file_content_key(rom_file: RomFile) -> tuple[str, str, str] | None:
    """Identity of a file by content, or None when it can't be identified.

    All three hashes are required, mirroring `get_matching_missing_rom`: a
    partial match is not strong enough to move a row onto a different file.
    """
    if not (rom_file.crc_hash and rom_file.md5_hash and rom_file.sha1_hash):
        return None
    return (rom_file.crc_hash, rom_file.md5_hash, rom_file.sha1_hash)


def normalize_catalog_logical_path(path: str) -> str:
    """Normalize catalog identity without weakening exact path matching."""
    return path.replace("\\", "/").strip("/")


def _cache_value_to_str(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bytes):
        return value.decode()
    return str(value)


def _filter_values_cache_version() -> str:
    return _cache_value_to_str(sync_cache.get(ROM_FILTERS_CACHE_VERSION_KEY)) or "0"


def _filter_values_cache_keys_key(version: str) -> str:
    return f"filter_values:keys:v{version}"


def _filter_values_redis_key(cache_key: str, version: str) -> str:
    return f"filter_values:{ROM_FILTERS_CACHE_SCHEMA_VERSION}:{cache_key}:v{version}"


def _store_versioned_cache(redis_key: str, version: str, result: Any) -> None:
    version_keys_set = _filter_values_cache_keys_key(version)
    with sync_cache.pipeline() as pipe:
        try:
            pipe.watch(ROM_FILTERS_CACHE_VERSION_KEY)
            current_version = (
                _cache_value_to_str(pipe.get(ROM_FILTERS_CACHE_VERSION_KEY)) or "0"
            )
            if current_version != version:
                pipe.unwatch()
            else:
                pipe.multi()
                pipe.set(redis_key, json.dumps(result), ex=ROM_FILTERS_CACHE_TTL)
                pipe.sadd(version_keys_set, redis_key)
                pipe.expire(version_keys_set, ROM_FILTERS_CACHE_TTL)
                pipe.execute()
        except WatchError:
            pass


def _create_metadata_id_case(
    prefix: str,
    id_column: ColumnElement,
    platform_id_column: ColumnElement,
):
    return case(
        (
            id_column.isnot(None),
            func.concat(
                f"{prefix}-",
                platform_id_column,
                "-",
                id_column,
            ),
        ),
        else_=None,
    )
