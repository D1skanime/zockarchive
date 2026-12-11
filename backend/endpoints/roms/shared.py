# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from .base import *


def build_unscoped_sidecar_cache_key(
    user_id: int,
    order_by: str,
    order_dir: str,
    group_by_meta_id: bool,
    is_unscoped: bool,
) -> str | None:
    """Cache key for the unscoped library sidecars (char index, filter values,
    rom id index). Returns None for scoped/searched sets, which are computed live.
    The computed values depend on user, ordering and grouping, so all are part
    of the key.

    What counts as unscoped differs per sidecar, so the caller decides: the char
    index and the id index narrow with every filter, while the filter-value list
    is built from a query that only applies platform / collection / search.
    """
    if not is_unscoped:
        return None

    return (
        f"all:u{user_id}"
        f":o{order_by.lower()}:d{order_dir.lower()}:g{int(group_by_meta_id)}"
    )


class RomUpdateForm(BaseModel):
    igdb_id: str | None = Field(default=None, description="IGDB game ID.")
    steam_id: str | None = Field(default=None, description="Steam app ID.")
    sgdb_id: str | None = Field(default=None, description="SteamGridDB game ID.")
    moby_id: str | None = Field(default=None, description="MobyGames game ID.")
    ss_id: str | None = Field(default=None, description="ScreenScraper game ID.")
    ra_id: str | None = Field(default=None, description="RetroAchievements game ID.")
    launchbox_id: str | None = Field(default=None, description="LaunchBox game ID.")
    hasheous_id: str | None = Field(default=None, description="Hasheous game ID.")
    tgdb_id: str | None = Field(default=None, description="TheGamesDB game ID.")
    flashpoint_id: str | None = Field(default=None, description="Flashpoint game ID.")
    hltb_id: str | None = Field(default=None, description="HowLongToBeat game ID.")
    libretro_id: str | None = Field(default=None, description="Libretro thumbnail ID.")
    raw_igdb_metadata: str | None = Field(
        default=None, description="Raw IGDB metadata as JSON string."
    )
    raw_moby_metadata: str | None = Field(
        default=None, description="Raw MobyGames metadata as JSON string."
    )
    raw_ss_metadata: str | None = Field(
        default=None, description="Raw ScreenScraper metadata as JSON string."
    )
    raw_launchbox_metadata: str | None = Field(
        default=None, description="Raw LaunchBox metadata as JSON string."
    )
    raw_hasheous_metadata: str | None = Field(
        default=None, description="Raw Hasheous metadata as JSON string."
    )
    raw_flashpoint_metadata: str | None = Field(
        default=None, description="Raw Flashpoint metadata as JSON string."
    )
    raw_hltb_metadata: str | None = Field(
        default=None, description="Raw HowLongToBeat metadata as JSON string."
    )
    raw_manual_metadata: str | None = Field(
        default=None, description="Raw manual metadata as JSON string."
    )
    name: str | None = None
    name_sort_key: str | None = None
    summary: str | None = None
    fs_name: str | None = None
    url_cover: str | None = None
    url_manual: str | None = None


class RomUserData(BaseModel):
    is_main_sibling: bool | None = Field(
        default=None, description="Whether this rom is the main sibling."
    )
    backlogged: bool | None = Field(
        default=None, description="Whether this rom is in the backlog."
    )
    now_playing: bool | None = Field(
        default=None, description="Whether this rom is currently being played."
    )
    hidden: bool | None = Field(default=None, description="Whether this rom is hidden.")
    rating: int | None = Field(
        default=None, description="User rating for this rom (0-10).", ge=0, le=10
    )
    difficulty: int | None = Field(
        default=None,
        description="User difficulty rating for this rom (0-10).",
        ge=0,
        le=10,
    )
    completion: int | None = Field(
        default=None,
        description="User completion percentage for this rom (0-100).",
        ge=0,
        le=100,
    )
    status: RomUserStatus | None = Field(
        default=None, description="User play status for this rom."
    )


async def parse_rom_update_form(
    request: Request,
    igdb_id: str | None = Form(default=None),
    steam_id: str | None = Form(default=None),
    sgdb_id: str | None = Form(default=None),
    moby_id: str | None = Form(default=None),
    ss_id: str | None = Form(default=None),
    ra_id: str | None = Form(default=None),
    launchbox_id: str | None = Form(default=None),
    hasheous_id: str | None = Form(default=None),
    tgdb_id: str | None = Form(default=None),
    flashpoint_id: str | None = Form(default=None),
    hltb_id: str | None = Form(default=None),
    libretro_id: str | None = Form(default=None),
    raw_igdb_metadata: str | None = Form(default=None),
    raw_moby_metadata: str | None = Form(default=None),
    raw_ss_metadata: str | None = Form(default=None),
    raw_launchbox_metadata: str | None = Form(default=None),
    raw_hasheous_metadata: str | None = Form(default=None),
    raw_flashpoint_metadata: str | None = Form(default=None),
    raw_hltb_metadata: str | None = Form(default=None),
    raw_manual_metadata: str | None = Form(default=None),
    name: str | None = Form(default=None),
    name_sort_key: str | None = Form(default=None),
    summary: str | None = Form(default=None),
    fs_name: str | None = Form(default=None),
    url_cover: str | None = Form(default=None),
    url_manual: str | None = Form(default=None),
) -> RomUpdateForm:
    # Preserve "field was provided" behavior used by update logic.
    form_keys = set((await request.form()).keys())
    field_values = {
        "igdb_id": igdb_id,
        "steam_id": steam_id,
        "sgdb_id": sgdb_id,
        "moby_id": moby_id,
        "ss_id": ss_id,
        "ra_id": ra_id,
        "launchbox_id": launchbox_id,
        "hasheous_id": hasheous_id,
        "tgdb_id": tgdb_id,
        "flashpoint_id": flashpoint_id,
        "hltb_id": hltb_id,
        "libretro_id": libretro_id,
        "raw_igdb_metadata": raw_igdb_metadata,
        "raw_moby_metadata": raw_moby_metadata,
        "raw_ss_metadata": raw_ss_metadata,
        "raw_launchbox_metadata": raw_launchbox_metadata,
        "raw_hasheous_metadata": raw_hasheous_metadata,
        "raw_flashpoint_metadata": raw_flashpoint_metadata,
        "raw_hltb_metadata": raw_hltb_metadata,
        "raw_manual_metadata": raw_manual_metadata,
        "name": name,
        "name_sort_key": name_sort_key,
        "summary": summary,
        "fs_name": fs_name,
        "url_cover": url_cover,
        "url_manual": url_manual,
    }

    return RomUpdateForm.model_validate(
        {field: value for field, value in field_values.items() if field in form_keys}
    )


def parse_raw_metadata(form_data: RomUpdateForm, form_key: str) -> dict | None:
    if form_key not in form_data.model_fields_set:
        return None

    raw_json = getattr(form_data, form_key, None)
    if not raw_json or str(raw_json).strip() == "":
        return None

    try:
        return json.loads(str(raw_json))
    except json.JSONDecodeError as e:
        log.warning(f"Invalid JSON for {form_key}: {e}")
        return None


class CustomLimitOffsetParams(LimitOffsetParams):
    # Temporarily increase the limit until we can implement pagination on all apps
    limit: int = Query(50, ge=1, le=10_000, description="Page size limit")
    offset: int = Query(0, ge=0, description="Page offset")


class CustomLimitOffsetPage[T: BaseModel](LimitOffsetPage[T]):
    total: GreaterEqualZero | None
    char_index: dict[str, int] = Field(default_factory=dict)
    rom_id_index: list[int] = Field(default_factory=list)
    filter_values: RomFiltersDict
    __params_type__ = CustomLimitOffsetParams
