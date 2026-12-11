"""Provider-Metadaten für die manuelle ROM-Aktualisierung."""

# mypy: disable-error-code="name-defined"
# ruff: noqa: F403, F405
from .base import *
from .shared import *


def apply_raw_metadata(
    cleaned_data: dict[str, Any],
    rom: Any,
    form_data: RomUpdateForm,
    provided_fields: set[str],
) -> None:
    raw_igdb_metadata = parse_raw_metadata(form_data, "raw_igdb_metadata")
    raw_moby_metadata = parse_raw_metadata(form_data, "raw_moby_metadata")
    raw_ss_metadata = parse_raw_metadata(form_data, "raw_ss_metadata")
    raw_launchbox_metadata = parse_raw_metadata(form_data, "raw_launchbox_metadata")
    raw_hasheous_metadata = parse_raw_metadata(form_data, "raw_hasheous_metadata")
    raw_flashpoint_metadata = parse_raw_metadata(form_data, "raw_flashpoint_metadata")
    raw_hltb_metadata = parse_raw_metadata(form_data, "raw_hltb_metadata")
    raw_manual_metadata = parse_raw_metadata(form_data, "raw_manual_metadata")
    if cleaned_data["igdb_id"] and raw_igdb_metadata is not None:
        cleaned_data["igdb_metadata"] = raw_igdb_metadata
    if cleaned_data["moby_id"] and raw_moby_metadata is not None:
        cleaned_data["moby_metadata"] = raw_moby_metadata
    if cleaned_data["ss_id"] and raw_ss_metadata is not None:
        raw_ss_metadata.pop("text_variants", None)
        cleaned_data["ss_metadata"] = {
            **(rom.ss_metadata or {} if cleaned_data["ss_id"] == rom.ss_id else {}),
            **raw_ss_metadata,
        }
    if cleaned_data["launchbox_id"] and raw_launchbox_metadata is not None:
        cleaned_data["launchbox_metadata"] = raw_launchbox_metadata
    if cleaned_data["hasheous_id"] and raw_hasheous_metadata is not None:
        cleaned_data["hasheous_metadata"] = raw_hasheous_metadata
    if cleaned_data["flashpoint_id"] and raw_flashpoint_metadata is not None:
        cleaned_data["flashpoint_metadata"] = raw_flashpoint_metadata
    if cleaned_data["hltb_id"] and raw_hltb_metadata is not None:
        cleaned_data["hltb_metadata"] = raw_hltb_metadata
    manual_metadata = dict(rom.manual_metadata or {})
    if raw_manual_metadata is not None:
        manual_metadata.update(raw_manual_metadata)
    if "name" in provided_fields:
        manual_metadata["name"] = True
    if "summary" in provided_fields:
        manual_metadata["summary"] = True
    if raw_manual_metadata and "pc_release_date" in raw_manual_metadata:
        manual_metadata["pc_release_date"] = True
    if raw_manual_metadata is not None or {"name", "summary"} & provided_fields:
        cleaned_data["manual_metadata"] = manual_metadata


async def fetch_provider_metadata(
    cleaned_data: dict[str, Any],
    rom: Any,
    form_data: RomUpdateForm,
    captured_locale: str,
) -> dict[str, object] | None:
    if (
        cleaned_data["flashpoint_id"]
        and cleaned_data["flashpoint_id"] != rom.flashpoint_id
    ):
        flashpoint_rom = await meta_flashpoint_handler.get_rom_by_id(
            cleaned_data["flashpoint_id"]
        )
        if flashpoint_rom.get("flashpoint_id"):
            cleaned_data.update(flashpoint_rom)
    elif rom.flashpoint_id and not cleaned_data["flashpoint_id"]:
        cleaned_data.update({"flashpoint_id": None, "flashpoint_metadata": {}})
    if (
        cleaned_data["launchbox_id"]
        and int(cleaned_data["launchbox_id"]) != rom.launchbox_id
    ):
        launchbox_rom = await meta_launchbox_handler.get_rom_by_id(
            cleaned_data["launchbox_id"],
            fs_name=rom.fs_name,
            platform_slug=rom.platform_slug,
        )
        if launchbox_rom.get("launchbox_id"):
            metadata = launchbox_rom.get("launchbox_metadata")
            if metadata:
                populate_rom_specific_paths(metadata, rom)
            cleaned_data.update(launchbox_rom)
    elif rom.launchbox_id and not cleaned_data["launchbox_id"]:
        cleaned_data.update({"launchbox_id": None, "launchbox_metadata": {}})
    if cleaned_data["ra_id"] and int(cleaned_data["ra_id"]) != rom.ra_id:
        ra_rom = await meta_ra_handler.get_rom_by_id(rom, ra_id=cleaned_data["ra_id"])
        if ra_rom.get("ra_id"):
            cleaned_data.update(ra_rom)
    elif rom.ra_id and not cleaned_data["ra_id"]:
        cleaned_data.update({"ra_id": None, "ra_metadata": {}})
    if cleaned_data["moby_id"] and int(cleaned_data["moby_id"]) != rom.moby_id:
        moby_rom = await meta_moby_handler.get_rom_by_id(
            int(cleaned_data.get("moby_id", ""))
        )
        if moby_rom.get("moby_id"):
            cleaned_data.update(moby_rom)
    elif rom.moby_id and not cleaned_data["moby_id"]:
        cleaned_data.update({"moby_id": None, "moby_metadata": {}})
    cleaned_data.update(
        await update_ss_provider(
            meta_ss_handler,
            rom,
            cleaned_data["ss_id"],
            str(form_data.name or rom.name or rom.fs_name),
            captured_locale,
        )
    )
    if cleaned_data["steam_id"] and int(cleaned_data["steam_id"]) != rom.steam_id:
        steam_rom = await meta_steam_handler.get_rom_by_id(
            int(cleaned_data["steam_id"]),
            rom.platform_slug,
            metadata_locale=captured_locale,
        )
        if steam_rom.get("steam_id"):
            cleaned_data.update(steam_rom)
    elif rom.steam_id and not cleaned_data["steam_id"]:
        cleaned_data.update({"steam_id": None, "steam_metadata": {}})
    manual_igdb_media: dict[str, object] | None = None
    if cleaned_data["igdb_id"] and int(cleaned_data["igdb_id"]) != rom.igdb_id:
        igdb_rom = await meta_igdb_handler.get_rom_by_id(rom, cleaned_data["igdb_id"])
        if igdb_rom.get("igdb_id"):
            cleaned_data.update(igdb_rom)
            manual_igdb_media = rm.retain_igdb_media(cleaned_data, igdb_rom)
    elif rom.igdb_id and not cleaned_data["igdb_id"]:
        cleaned_data.update({"igdb_id": None, "igdb_metadata": {}})
    cleaned_data.pop("url_artworks", None)
    url_screenshots = cleaned_data.get("url_screenshots", [])
    screenshots_changed = pydash.xor(url_screenshots, rom.url_screenshots or [])
    if url_screenshots:
        try:
            path_screenshots = await fs_resource_handler.get_rom_screenshots(
                rom=rom,
                overwrite=bool(screenshots_changed),
                url_screenshots=[add_ss_auth_to_url(u) for u in url_screenshots],
            )
            cleaned_data.update(
                {"path_screenshots": path_screenshots, "url_screenshots": []}
            )
        except ValidationError as e:
            log.error(f"Invalid screenshot URL in update_rom: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e)) from e
    return manual_igdb_media
