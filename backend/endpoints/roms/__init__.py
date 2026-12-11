"""ROM API router assembled from focused route modules.

The public module remains the compatibility surface for existing imports and
patches. Route decorators run while the focused modules are imported below.
"""

# ruff: noqa: F401,F403,F405
from .base import *
from .content import _deliver_rom_content, get_rom_content, head_rom_content
from .listing import get_roms
from .lookup import (
    download_roms,
    get_rom,
    get_rom_by_hash,
    get_rom_by_metadata_provider,
    get_rom_filters,
    get_rom_identifiers,
    get_rom_simple,
)
from .mutations import update_rom
from .shared import *
from .user_mutations import convert_rom_to_folder, update_rom_user

__all__ = [
    "router",
    "refresh_affected_smart_collections",
    "build_unscoped_sidecar_cache_key",
    "get_roms",
    "get_rom",
    "get_rom_by_hash",
    "get_rom_by_metadata_provider",
    "get_rom_filters",
    "get_rom_identifiers",
    "get_rom_simple",
    "get_rom_content",
    "head_rom_content",
    "download_roms",
    "_deliver_rom_content",
    "update_rom",
    "update_rom_user",
    "convert_rom_to_folder",
]
