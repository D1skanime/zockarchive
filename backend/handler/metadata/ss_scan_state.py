from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Final

from fastapi import HTTPException, status

from adapters.services.screenscraper import (
    ScreenScraperRateLimitError,
    get_account_limits,
    is_screenscraper_url,
    prime_account_limits,
    reset_scan_state,
)
from adapters.services.screenscraper_types import SSGame
from config import SCREENSCRAPER_PASSWORD, SCREENSCRAPER_USER
from config.config_manager import MetadataMediaType
from config.config_manager import config_manager as cm
from handler.filesystem.base_handler import region_name_to_provider_shortcode
from logger.formatter import highlight as hl
from logger.logger import log
from models.rom import Rom

from .base_handler import UniversalPlatformSlug as UPS
from .base_handler import restore_sensitive_query_params

SENSITIVE_KEYS = {"ssid", "sspassword"}
NOTGAME_NAME_PREFIX: Final = "ZZZ(NOTGAME)"
SS_TAG_REGEX = re.compile(r"\(ssfr-(\d+)\)", re.IGNORECASE)
_ISO_EXTENSIONS: Final = frozenset({"iso", "cue", "chd", "gdi", "cdi", "bin"})


def extract_ss_id_from_filename(fs_name: str) -> int | None:
    """Extract the ScreenScraper ID from a filename tag."""
    match = SS_TAG_REGEX.search(fs_name)
    return int(match.group(1)) if match else None


@dataclass
class _ScanState:
    """The ScreenScraper bookkeeping that lives for the length of one scan."""

    # ROMs whose ScreenScraper lookup was refused for exceeding the per-minute
    # rate. They are saved without ScreenScraper metadata, so the scan reports
    # them rather than leaving the gap to be noticed as missing box art later.
    rate_limited_rom_names: set[str] = field(default_factory=set)

    # The quota line last logged, so an unchanged one is not repeated.
    last_quota_logged: str | None = None

    def reset(self) -> None:
        self.rate_limited_rom_names.clear()
        self.last_quota_logged = None


_scan_state = _ScanState()


def note_rate_limited_rom(fs_name: str) -> None:
    if fs_name in _scan_state.rate_limited_rom_names:
        return

    log.warning(
        f"ScreenScraper rate limit reached, skipping ScreenScraper metadata for {fs_name}"
    )
    _scan_state.rate_limited_rom_names.add(fs_name)


def get_rate_limited_rom_names() -> list[str]:
    return sorted(_scan_state.rate_limited_rom_names)


def reset_rate_limited_roms() -> None:
    _scan_state.rate_limited_rom_names.clear()


async def begin_scan() -> None:
    """Ready ScreenScraper for a scan, and report what the account has left.

    Last scan's learned limits, tripped quota breaker and skipped ROMs are
    dropped rather than inherited. The allowances then get read up front, so
    pacing and the thread cap are right from the first request instead of from
    the first response.
    """
    _scan_state.reset()
    reset_scan_state()

    await prime_account_limits()
    log_quota()


def log_quota() -> None:
    """Report how much of the ScreenScraper daily quota is left.

    ScreenScraper sends the counters with every response, so a scan heading for
    the wall is visible before it gets there. Repeats are dropped: the last
    platform and the end-of-scan summary would otherwise print the same numbers
    twice in a row.
    """
    limits = get_account_limits()
    if limits is None:
        return

    description = limits.describe()
    if description == _scan_state.last_quota_logged:
        return

    _scan_state.last_quota_logged = description
    log.info(description)


def log_scan_summary() -> None:
    """Close out a scan with the quota left and the ROMs rate limiting cost us."""
    log_quota()

    skipped_roms = get_rate_limited_rom_names()
    if not skipped_roms:
        return

    log.warning(
        f"{hl('Skipped')} ScreenScraper metadata for {hl(str(len(skipped_roms)))} "
        f"roms after repeated rate limiting:"
    )
    for fs_name in skipped_roms:
        log.warning(f" - {fs_name}")


def add_ss_auth_to_url(url: str | None) -> str:
    """Re-add SS user credentials to a media URL at download time (never stored).

    Only injects credentials for screenscraper.fr URLs; returns other URLs
    unchanged to avoid leaking credentials to third-party sources.
    """
    if not url or not is_screenscraper_url(url):
        return url or ""

    if not SCREENSCRAPER_USER or not SCREENSCRAPER_PASSWORD:
        return url

    return restore_sensitive_query_params(
        url,
        {
            "ssid": SCREENSCRAPER_USER,
            "sspassword": SCREENSCRAPER_PASSWORD,
        },
    )


def get_preferred_regions(
    rom: Rom | None = None, *, for_media: bool = False
) -> list[str]:
    """Get preferred regions, prepending the rom's own region tags when available.

    When a rom is tagged with multiple regions (e.g. "(Japan, USA)"), the rom's
    own tags are reordered according to the user's SCAN_REGION_PRIORITY so the
    user's preference wins among the regions the file is actually tagged as.
    Filename-tagged regions not present in the priority list keep their relative
    order and follow the prioritized ones.

    With SCAN_REGION_MODE set to "prefer_config" and for_media=True, the
    configured priority is authoritative instead: config regions come first and
    the rom's own tags become the fallback when the config regions have no
    media. The mode only applies to media selection; name and release-date
    selection always keep the rom-tags-first ordering.
    """
    config = cm.get_config()
    priority = config.SCAN_REGION_PRIORITY

    rom_codes: list[str] = []
    if rom is not None and isinstance(rom.regions, list):
        for region_name in rom.regions:
            code = region_name_to_provider_shortcode(region_name)
            if code:
                rom_codes.append(code)
        rom_codes.sort(
            key=lambda code: priority.index(code) if code in priority else len(priority)
        )

    if for_media and config.SCAN_REGION_MODE == "prefer_config":
        ordered = priority + rom_codes
    else:
        ordered = rom_codes + priority

    return list(dict.fromkeys(ordered + ["us", "wor", "ss", "eu", "jp", "cus"])) + [
        "unk"
    ]


def get_preferred_languages() -> list[str]:
    """Get preferred languages from config.

    Falls back to English when the list is empty, so clearing the setting does
    not blank out every description.
    """
    config = cm.get_config()
    return list(dict.fromkeys(config.SCAN_LANGUAGE_PRIORITY)) or ["en"]


def get_taxonomy_languages() -> list[str]:
    """Preferred languages, extended with ScreenScraper's taxonomy fallbacks."""
    return list(dict.fromkeys(get_preferred_languages() + ["en", "fr"]))


def get_preferred_media_types() -> list[MetadataMediaType]:
    """Get preferred media types from config"""
    config = cm.get_config()
    return [MetadataMediaType(media) for media in config.SCAN_MEDIA]


PS1_SS_ID: Final = 57
PS2_SS_ID: Final = 58
PS3_SS_ID: Final = 59
PSP_SS_ID: Final = 61
SWITCH_SS_ID: Final = 225
ARCADE_SS_ID: Final = 75
CPS1_SS_ID: Final = 6
CPS2_SS_ID: Final = 7
CPS3_SS_ID: Final = 8
ARCADES_SS_IDS: Final = [ARCADE_SS_ID, CPS1_SS_ID, CPS2_SS_ID, CPS3_SS_ID]

ACCEPTABLE_FILE_EXTENSIONS_BY_PLATFORM_SLUG = {
    UPS.DC: ["cue", "chd", "gdi", "cdi"],
    UPS.SEGACD: ["cue", "chd", "bin"],
    UPS.NGC: ["rvz", "iso", "gcz"],
}


def _is_daily_quota_error(exc: HTTPException) -> bool:
    """True for the 429 that means the daily quota is exhausted.

    The service trips a breaker on that one so the rest of the scan
    short-circuits. The per-minute rate limit shares the status code but clears
    on its own, so it is deliberately excluded: callers handle it separately.
    """
    return exc.status_code == status.HTTP_429_TOO_MANY_REQUESTS and not isinstance(
        exc, ScreenScraperRateLimitError
    )


def _is_notgame(game: SSGame) -> bool:
    if game.get("notgame") == "true":
        return True
    return any(
        name.get("text", "").upper().startswith(NOTGAME_NAME_PREFIX)
        for name in game.get("noms", [])
    )
