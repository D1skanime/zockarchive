import json
from pathlib import Path
from typing import TypedDict, cast

from handler.metadata.base_handler import UniversalPlatformSlug as UPS


class SlugToTGDBId(TypedDict):
    id: int
    name: str
    summary: str | None
    url_logo: str | None
    manufacturer: str | None
    developer: str | None
    media_medium: str | None
    cpu: str | None
    memory: str | None
    graphics: str | None
    sound: str | None
    display: str | None
    max_controllers: str | None


def _load_platforms() -> dict[UPS, SlugToTGDBId]:
    data_path = Path(__file__).with_name("za_tgdb_platforms.json")
    with data_path.open(encoding="utf-8") as data_file:
        serialized = json.load(data_file)

    return {
        UPS[slug]: cast(SlugToTGDBId, platform) for slug, platform in serialized.items()
    }


TGDB_PLATFORM_LIST = _load_platforms()
