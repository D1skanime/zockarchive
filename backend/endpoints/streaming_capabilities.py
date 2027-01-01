"""Save-state capabilities and validation shared by streaming requests."""

from typing import TypedDict

from fastapi import HTTPException

# Per-platform save-state capabilities, the single source of truth for how
# many save slots each emulator exposes. The broker enforces its own ceiling;
# this table lets RomM reject an out-of-range slot before calling the broker
# (a clean 422 instead of a broker 502) and ships the same numbers to the
# frontend via /config, so the slot selector is not a second hardcoded copy.


class PlatformCapabilities(TypedDict):
    max_slots: int  # manual save slots, selectable as 1..max_slots
    has_autosave: bool  # whether a dedicated autosave slot can be loaded
    autosave_slot: int  # that slot's index (loadable, not savable), 0 if none


# Keyed by platform slug (lowercase). A platform absent here gets no save-state
# UI until its broker's slot semantics are known.
_PLATFORM_CAPABILITIES: dict[str, PlatformCapabilities] = {
    # Dolphin (ngc, wii, wiiu): slots 1-7 manual, slot 8 autosave.
    "ngc": {"max_slots": 7, "has_autosave": True, "autosave_slot": 8},
    "wii": {"max_slots": 7, "has_autosave": True, "autosave_slot": 8},
    "wiiu": {"max_slots": 7, "has_autosave": True, "autosave_slot": 8},
    # PCSX2 (ps2) and xemu (xbox): slots 1-9 manual, slot 10 autosave.
    "ps2": {"max_slots": 9, "has_autosave": True, "autosave_slot": 10},
    "xbox": {"max_slots": 9, "has_autosave": True, "autosave_slot": 10},
}

_NO_CAPABILITIES: PlatformCapabilities = {
    "max_slots": 0,
    "has_autosave": False,
    "autosave_slot": 0,
}


def platform_capabilities(platform: str) -> PlatformCapabilities:
    """Save-state capabilities for a platform slug, or a no-slots default."""
    return _PLATFORM_CAPABILITIES.get(platform.lower(), _NO_CAPABILITIES)


# Coarse request-body bounds, derived from the table so the slot ranges live in
# exactly one place. The per-platform check in the routes is the tighter,
# authoritative guard; these just reject obviously out-of-range input up front.
_MAX_SAVE_SLOT = max(
    (c["max_slots"] for c in _PLATFORM_CAPABILITIES.values()), default=1
)
_MAX_LOAD_SLOT = max(
    (max(c["max_slots"], c["autosave_slot"]) for c in _PLATFORM_CAPABILITIES.values()),
    default=1,
)


def _assert_valid_slot(platform: str, slot: int, *, allow_autosave: bool) -> None:
    """Reject a slot the platform does not expose before hitting the broker."""
    caps = platform_capabilities(platform)
    valid = 1 <= slot <= caps["max_slots"]
    if allow_autosave and caps["has_autosave"] and slot == caps["autosave_slot"]:
        valid = True
    if not valid:
        raise HTTPException(
            status_code=422,
            detail=f"Slot {slot} is not available for platform '{platform}'",
        )
