"""Independent cartridge formats qualified for hierarchical inventories.

These are scanner structure facts, not a provider hash-candidate policy.
Ambiguous disc images, archives and install packages are intentionally absent.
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
