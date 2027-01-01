"""Finish metadata application, optional Steam enrichment, and persistence."""

from __future__ import annotations

from typing import Any, cast

from handler.database import db_rom_handler
from handler.filesystem import get_fs_rom_handler
from handler.filesystem.scan_media_publication import (
    merge_scan_rom,
    preserve_current_scan_media,
)
from handler.metadata import meta_sgdb_handler
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.playmatch_handler import PlaymatchRomMatch
from handler.metadata.rom_media import retain_provider_media_inventory
from handler.metadata.sgdb_handler import SGDBRom
from handler.metadata.steam_owned_media import reconcile_steam_patch_media
from handler.scan_metadata_discovery import (
    auto_link_parent_listed_steam_dlc_components,
    auto_link_pc_dlc_components,
    get_priority_ordered_metadata_sources,
)
from handler.scan_metadata_result import transfer_scan_decision_attribution
from handler.scan_types import MetadataSource, ScanType
from logger.formatter import BLUE, LIGHTYELLOW
from logger.formatter import highlight as hl
from logger.logger import log
from models.rom import Rom
from utils import emoji
from utils.scan_provider_observation import mark_provider_invoked

LOGGER_MODULE_NAME = {"module_name": "scan"}


async def finalize_metadata_scan(
    context: Any,
    resolved: tuple[Any, ...],
    metadata_handlers: dict[Any, dict[str, Any]],
    _runtime: Any,
):
    (
        igdb_handler_rom,
        moby_handler_rom,
        ss_handler_rom,
        ra_handler_rom,
        launchbox_handler_rom,
        hasheous_handler_rom,
        flashpoint_handler_rom,
        hltb_handler_rom,
        gamelist_handler_rom,
        libretro_handler_rom,
        steam_updates,
    ) = resolved
    rom_attrs = context.rom_attrs
    rom = context.rom
    had_confirmed_identity = rom.is_identified
    fs_rom = context.fs_rom
    platform = context.platform
    metadata_sources = context.metadata_sources
    scan_type = context.scan_type
    newly_added = context.newly_added
    metadata_only = context.metadata_only
    playmatch_hash_match = context.playmatch_hash_match
    get_match_files = context.get_match_files
    resolve_provider_fetch = context.resolve_provider_fetch
    record_provider_result = context.record_provider_result

    async def fetch_sgdb_details(playmatch_rom: PlaymatchRomMatch) -> SGDBRom:
        """Fetch SteamGridDB details for the ROM."""
        if MetadataSource.SGDB in metadata_sources and (
            newly_added
            or scan_type == ScanType.COMPLETE
            or (scan_type == ScanType.UPDATE and rom.sgdb_id)
            or (scan_type == ScanType.UNMATCHED and not rom.sgdb_id)
        ):
            mark_provider_invoked(meta_sgdb_handler.is_enabled())
            if scan_type == ScanType.UPDATE and rom.sgdb_id:
                return await meta_sgdb_handler.get_rom_by_id(rom.sgdb_id)

            if playmatch_rom["sgdb_id"] is not None:
                log.debug(
                    f"{hl(rom_attrs['fs_name'])} identified by Playmatch as SteamGridDB "
                    f"{hl(str(playmatch_rom['sgdb_id']), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
                    extra=LOGGER_MODULE_NAME,
                )
                return await meta_sgdb_handler.get_rom_by_id(playmatch_rom["sgdb_id"])

            file_name_no_tags = get_fs_rom_handler().get_file_name_with_no_tags(
                str(rom_attrs["fs_name"])
            )
            game_names = [
                igdb_handler_rom.get("name", None),
                hasheous_handler_rom.get("name", None),
                ss_handler_rom.get("name", None),
                moby_handler_rom.get("name", None),
                launchbox_handler_rom.get("name", None),
                gamelist_handler_rom.get("name", None),
                file_name_no_tags,
            ]
            valid_names = [name for name in game_names if name]
            return await meta_sgdb_handler.get_details_by_names(valid_names)
        return SGDBRom(sgdb_id=None)

    sgdb_hander_rom = (
        SGDBRom(sgdb_id=None)
        if metadata_only and MetadataSource.SGDB not in metadata_sources
        else await resolve_provider_fetch(
            MetadataSource.SGDB,
            fetch_sgdb_details(playmatch_hash_match),
            fs_rom["fs_name"],
            SGDBRom(sgdb_id=None),
            selected=MetadataSource.SGDB in metadata_sources,
        )
    )
    if MetadataSource.SGDB in metadata_sources:
        record_provider_result(
            MetadataSource.SGDB, fs_rom["fs_name"], rom=rom, files=get_match_files()
        )
    if sgdb_hander_rom.get("sgdb_id"):
        rom_attrs["sgdb_id"] = sgdb_hander_rom["sgdb_id"]
        sgdb_media = sgdb_hander_rom.get("provider_media")
        if isinstance(sgdb_media, dict):
            media_metadata: dict[str, object] = {
                "igdb_metadata": dict(rom_attrs.get("igdb_metadata") or {})
            }
            retain_provider_media_inventory(
                media_metadata, "sgdb", cast(dict[str, object], sgdb_media)
            )
            rom_attrs["igdb_metadata"] = media_metadata["igdb_metadata"]
        # Apply SGDB's cover only when it outranks every other source that
        # already produced one under the cover priority, and never over a
        # manually uploaded cover preserved by the UNMATCHED/UPDATE block above.
        sgdb_cover = sgdb_hander_rom.get("url_cover")
        manual_cover_preserved = (
            not newly_added
            and scan_type in (ScanType.UNMATCHED, ScanType.UPDATE)
            and rom.path_cover_s
        )
        if sgdb_cover and not manual_cover_preserved and not metadata_only:
            cover_sources = [
                name
                for name, fields in metadata_handlers.items()
                if fields["handler"].get("url_cover")
            ]
            ranked = get_priority_ordered_metadata_sources(
                cover_sources + [MetadataSource.SGDB], "url_cover"
            )
            if ranked[0] == MetadataSource.SGDB:
                rom_attrs["url_cover"] = sgdb_cover
    log.info(
        f"{hl(rom_attrs['fs_name'])} identified as {hl(rom_attrs.get('name', rom.fs_name), color=BLUE)} {emoji.EMOJI_ALIEN_MONSTER}",
        extra=LOGGER_MODULE_NAME,
    )
    if fs_rom["nested"]:
        for file in fs_rom["files"]:
            log.info(
                f"\t · {hl(file.file_name, color=LIGHTYELLOW)}",
                extra=LOGGER_MODULE_NAME,
            )
    rom_attrs["missing_from_fs"] = False
    scanned_rom = Rom(**rom_attrs)
    transfer_scan_decision_attribution(rom, scanned_rom)
    # The post-publication stage needs this durable before/after fact. It runs
    # after provider inventory admission, when the owned catalog is available.
    scanned_rom._initialize_owned_media_on_first_identity = (
        not had_confirmed_identity and scanned_rom.is_identified
    )
    # A confirmed Libretro match with no Named Title is a real empty result,
    # not a transport failure. Carry that distinction through media-reference
    # preservation so the old title-screen path is retired, while an absent
    # match still keeps its prior fallback.
    if (
        libretro_handler_rom.get("libretro_id")
        and libretro_handler_rom.get("title_screens_checked")
        and not libretro_handler_rom.get("url_title_screens")
    ):
        scanned_rom._clear_scan_media_fields = {"libretro_metadata"}
    preserve_current_scan_media(scanned_rom)
    steam_metadata = steam_updates.get("metadata")
    has_steam_metadata = isinstance(steam_metadata, dict) and bool(steam_metadata)
    has_steam_media = isinstance(steam_updates.get("media"), dict) and bool(
        steam_updates["media"]
    )
    has_steam_patch = bool(steam_updates)
    # D-04/D-06/D-07: Structured Steam data and provider candidates are applied
    # only after the ROM has a durable identity. Media never uses legacy URLs.
    if has_steam_patch:
        durable_rom = merge_scan_rom(scanned_rom)
        # MariaDB rounds the optimistic-lock timestamp at persistence. Reload it
        # before the owned-media transaction so its compare-and-swap can succeed.
        refreshed_rom = db_rom_handler.get_physical_rom(durable_rom.id)
        if refreshed_rom is not None:
            durable_rom = refreshed_rom
        if has_steam_metadata:
            # `roms_metadata` derives its PC fields from `Rom.igdb_metadata`.
            # Persist the guarded Steam structured-field overlay through the Rom
            # row so MariaDB never attempts to update that derived view.
            igdb_metadata = scanned_rom.igdb_metadata
            merged_igdb_metadata = (
                dict(igdb_metadata) if isinstance(igdb_metadata, dict) else {}
            )
            merged_igdb_metadata.update(steam_metadata)
            scanned_rom.igdb_metadata = merged_igdb_metadata
            applied = db_rom_handler.apply_pc_igdb_enrichment(
                durable_rom.id,
                durable_rom.updated_at,
                {"igdb_metadata": merged_igdb_metadata},
            )
            if applied is not None:
                durable_rom = applied
        if has_steam_media and not metadata_only:
            await reconcile_steam_patch_media(
                durable_rom, steam_updates, force=scan_type == ScanType.COMPLETE
            )
        if has_steam_metadata:
            refreshed_rom = db_rom_handler.get_physical_rom(durable_rom.id)
            if refreshed_rom is not None:
                components = getattr(refreshed_rom, "components", [])
                if not metadata_only:
                    auto_link_pc_dlc_components(refreshed_rom, components)
                    await auto_link_parent_listed_steam_dlc_components(refreshed_rom)
                else:
                    await auto_link_parent_listed_steam_dlc_components(
                        refreshed_rom, link_missing=False
                    )
        return scanned_rom
    if (
        not metadata_only
        and platform.slug == UPS.WIN
        and (newly_added or not scanned_rom.steam_id)
    ):
        # The mapped scan already created this durable catalog target. Never pass
        # a filesystem path to automation, only the persisted ROM and components.
        durable_rom = merge_scan_rom(scanned_rom)
    return scanned_rom
