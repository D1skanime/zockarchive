"""Independent cartridge formats qualified for hierarchical inventories.

These are scanner structure facts, not a provider hash-candidate policy.
Archives are indivisible scanner sources; their contents are never split here.
"""

from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.ss_main_file_candidates import FOLDER_CARTRIDGE_EXTENSIONS

INDEPENDENT_CARTRIDGES = {
    **FOLDER_CARTRIDGE_EXTENSIONS,
    UPS.NES: frozenset({"nes"}),
    UPS.SNES: frozenset({"sfc", "smc"}),
    UPS.N64: frozenset({"z64", "n64", "v64"}),
    UPS.NDS: frozenset({"nds"}),
    UPS.N3DS: frozenset({"3ds"}),
    UPS.GENESIS: frozenset({"md", "gen", "bin"}),
    UPS.SMS: frozenset({"sms"}),
    UPS.GAMEGEAR: frozenset({"gg"}),
}

INDEPENDENT_CARTRIDGES = {
    platform: extensions | {"zip", "7z"}
    for platform, extensions in INDEPENDENT_CARTRIDGES.items()
}

# These are safe only as the sole direct source at the mapping root.  Multiple
# images or installers need grouping evidence and must not be split by suffix.
SINGLE_ROOT_SOURCES = {
    "pc": frozenset({"exe", "msi"}),
    "win": frozenset({"exe", "msi"}),
    "windows": frozenset({"exe", "msi"}),
    UPS.PS3: frozenset({"iso"}),
    UPS.PS2: frozenset({"iso", "chd"}),
    UPS.PSX: frozenset({"chd"}),
    UPS.PSP: frozenset({"iso", "cso"}),
    UPS.SATURN: frozenset({"chd"}),
    UPS.SEGACD: frozenset({"chd"}),
    UPS.DC: frozenset({"chd", "cdi"}),
    UPS.NGC: frozenset({"iso", "rvz", "gcz"}),
    UPS.WII: frozenset({"rvz", "wbfs"}),
}
