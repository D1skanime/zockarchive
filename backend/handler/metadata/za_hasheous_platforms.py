import json
from pathlib import Path
from typing import TypedDict, cast

from handler.metadata.base_handler import UniversalPlatformSlug as UPS


class SlugToHasheousId(TypedDict):
    id: int
    name: str
    igdb_id: int | None
    igdb_slug: str | None
    tgdb_id: int | None
    ra_id: int | None


def _load_platforms() -> dict[UPS, SlugToHasheousId]:
    data_path = Path(__file__).with_name("za_hasheous_platforms.json")
    with data_path.open(encoding="utf-8") as data_file:
        serialized = json.load(data_file)

    return {
        UPS[slug]: cast(SlugToHasheousId, platform)
        for slug, platform in serialized.items()
    }


HASHEOUS_PLATFORM_LIST = _load_platforms()
