from typing import NotRequired, TypedDict

from config import TGDB_API_ENABLED

from .base_handler import MetadataHandler
from .base_handler import UniversalPlatformSlug as UPS
from .za_tgdb_platforms import TGDB_PLATFORM_LIST


class TGDBPlatform(TypedDict):
    slug: str
    tgdb_id: int | None
    name: NotRequired[str]
    family_name: NotRequired[str | None]
    url_logo: NotRequired[str | None]


class TGDBGameRom(TypedDict):
    tgdb_id: int


class TGDBHandler(MetadataHandler):
    def __init__(self) -> None:
        self.BASE_URL = "https://api.thegamesdb.net/v1"
        self.platform_endpoint = f"{self.BASE_URL}/Lookup/Platforms"
        self.games_endpoint = f"{self.BASE_URL}/Lookup/ByHash"

    @classmethod
    def is_enabled(cls) -> bool:
        return TGDB_API_ENABLED

    async def heartbeat(self) -> bool:
        return self.is_enabled()

    def get_platform(self, slug: str) -> TGDBPlatform:
        if slug not in TGDB_PLATFORM_LIST:
            return TGDBPlatform(tgdb_id=None, slug=slug)

        platform = TGDB_PLATFORM_LIST[UPS(slug)]

        return TGDBPlatform(
            tgdb_id=platform["id"],
            slug=slug,
            name=platform["name"],
            family_name=platform["manufacturer"],
            url_logo=platform["url_logo"],
        )
