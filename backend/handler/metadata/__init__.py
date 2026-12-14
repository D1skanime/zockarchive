"""Lazy provider registry that avoids filesystem initialization cycles.

Filesystem handlers import metadata base contracts while the provider registry
also needs filesystem-aware providers. Construct providers only when an
application boundary requests a registry entry, after filesystem setup has
completed.
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

_PROVIDERS = {
    "meta_igdb_handler": (".igdb_handler", "IGDBHandler"),
    "meta_moby_handler": (".moby_handler", "MobyGamesHandler"),
    "meta_ss_handler": (".ss_handler", "SSHandler"),
    "meta_sgdb_handler": (".sgdb_handler", "SGDBBaseHandler"),
    "meta_ra_handler": (".ra_handler", "RAHandler"),
    "meta_playmatch_handler": (".playmatch_handler", "PlaymatchHandler"),
    "meta_launchbox_handler": (".launchbox_handler", "LaunchboxHandler"),
    "meta_libretro_handler": (".libretro_handler", "LibretroHandler"),
    "meta_hasheous_handler": (".hasheous_handler", "HasheousHandler"),
    "meta_tgdb_handler": (".tgdb_handler", "TGDBHandler"),
    "meta_flashpoint_handler": (".flashpoint_handler", "FlashpointHandler"),
    "meta_gamelist_handler": (".gamelist_handler", "GamelistHandler"),
    "meta_hltb_handler": (".hltb_handler", "HLTBHandler"),
    "meta_steam_handler": (".steam_handler", "SteamHandler"),
}

_HANDLERS = {
    "FlashpointHandler": (".flashpoint_handler", "FlashpointHandler"),
    "GamelistHandler": (".gamelist_handler", "GamelistHandler"),
    "HasheousHandler": (".hasheous_handler", "HasheousHandler"),
    "HLTBHandler": (".hltb_handler", "HLTBHandler"),
    "IGDBHandler": (".igdb_handler", "IGDBHandler"),
    "LaunchboxHandler": (".launchbox_handler", "LaunchboxHandler"),
    "LibretroHandler": (".libretro_handler", "LibretroHandler"),
    "MobyGamesHandler": (".moby_handler", "MobyGamesHandler"),
    "PlaymatchHandler": (".playmatch_handler", "PlaymatchHandler"),
    "RAHandler": (".ra_handler", "RAHandler"),
    "SGDBBaseHandler": (".sgdb_handler", "SGDBBaseHandler"),
    "SSHandler": (".ss_handler", "SSHandler"),
    "SteamHandler": (".steam_handler", "SteamHandler"),
    "TGDBHandler": (".tgdb_handler", "TGDBHandler"),
}


def __getattr__(name: str) -> Any:
    """Construct and cache provider singletons only at their first use."""
    provider = _PROVIDERS.get(name)
    if provider is not None:
        module_name, class_name = provider
        value = getattr(import_module(module_name, __name__), class_name)()
        globals()[name] = value
        return value

    handler = _HANDLERS.get(name)
    if handler is not None:
        module_name, class_name = handler
        value = getattr(import_module(module_name, __name__), class_name)
        globals()[name] = value
        return value

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [*_PROVIDERS, *_HANDLERS]
