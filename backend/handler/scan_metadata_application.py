"""Apply resolved provider data to the current ROM scan state."""

from __future__ import annotations

from typing import Any, Mapping

from config.config_manager import MetadataMediaType
from handler.filesystem import fs_resource_handler, get_fs_rom_handler
from handler.filesystem.scan_media_publication import preserve_current_scan_media
from handler.metadata.learning import ScanDecision, ScanDecisionLevel
from handler.scan_metadata_discovery import get_priority_ordered_metadata_sources
from handler.scan_metadata_fields import _apply_metadata_handler_fields
from handler.scan_metadata_result import transfer_scan_decision_attribution
from handler.scan_types import MetadataSource, ScanType
from logger.formatter import highlight as hl
from logger.logger import log
from models.rom import Rom
from utils import emoji

LOGGER_MODULE_NAME = {"module_name": "scan"}


def learned_provider_result_is_valid(
    decision: ScanDecision | None,
    *,
    platform_id: int,
    provider: str,
    identifier_field: str,
    result: Mapping[str, object],
) -> bool:
    """Accept a learned exact lookup only when its provider identity survives lookup.

    Personal and Community decisions are platform-scoped hints, not metadata
    authorities. A provider response must still identify the same
    provider-qualified target before the existing application path may consume it.
    """
    if decision is None or decision.level is not ScanDecisionLevel.EXACT:
        return False
    target = decision.exact_target_for(provider)
    return bool(
        target
        and decision.source.platform_id == platform_id
        and str(result.get(identifier_field)) == target.provider_id
    )


def apply_provider_metadata(context: Any, resolved: tuple[Any, ...], _runtime: Any):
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
    platform = context.platform
    metadata_sources = context.metadata_sources
    scan_type = context.scan_type
    newly_added = context.newly_added
    metadata_only = context.metadata_only
    hasheous_lookup_conclusive = context.hasheous_lookup_conclusive
    hasheous_hash_match = context.hasheous_hash_match

    metadata_handlers: dict[MetadataSource, dict] = {
        MetadataSource.STEAM: {
            "handler": steam_updates,
            "id_field": "steam_id",
            "metadata_field": "steam_metadata",
        },
        MetadataSource.IGDB: {
            "handler": igdb_handler_rom,
            "id_field": "igdb_id",
            "metadata_field": "igdb_metadata",
        },
        MetadataSource.MOBY: {
            "handler": moby_handler_rom,
            "id_field": "moby_id",
            "metadata_field": "moby_metadata",
        },
        MetadataSource.SS: {
            "handler": ss_handler_rom,
            "id_field": "ss_id",
            "metadata_field": "ss_metadata",
        },
        MetadataSource.RA: {
            "handler": ra_handler_rom,
            "id_field": "ra_id",
            "metadata_field": "ra_metadata",
        },
        MetadataSource.LAUNCHBOX: {
            "handler": launchbox_handler_rom,
            "id_field": "launchbox_id",
            "metadata_field": "launchbox_metadata",
        },
        MetadataSource.HASHEOUS: {
            "handler": hasheous_handler_rom,
            "id_field": "hasheous_id",
            "metadata_field": "hasheous_metadata",
        },
        MetadataSource.FLASHPOINT: {
            "handler": flashpoint_handler_rom,
            "id_field": "flashpoint_id",
            "metadata_field": "flashpoint_metadata",
        },
        MetadataSource.HLTB: {
            "handler": hltb_handler_rom,
            "id_field": "hltb_id",
            "metadata_field": "hltb_metadata",
        },
        MetadataSource.GAMELIST: {
            "handler": gamelist_handler_rom,
            "id_field": "gamelist_id",
            "metadata_field": "gamelist_metadata",
        },
        MetadataSource.LIBRETRO: {
            "handler": libretro_handler_rom,
            "id_field": "libretro_id",
            "metadata_field": "libretro_metadata",
        },
        MetadataSource.SGDB: {
            "handler": {},
            "id_field": "sgdb_id",
            "metadata_field": None,
        },
        MetadataSource.TGDB: {
            "handler": {},
            "id_field": "tgdb_id",
            "metadata_field": None,
        },
    }

    # For COMPLETE rescans, explicitly clear metadata IDs and metadata for unselected sources
    # This ensures that when a source is no longer selected, its data is removed from the ROM
    if not newly_added and scan_type == ScanType.COMPLETE and not metadata_only:
        for source, fields in metadata_handlers.items():
            if source not in metadata_sources:
                rom_attrs[fields["id_field"]] = None
                if fields["metadata_field"]:
                    rom_attrs[fields["metadata_field"]] = {}

        # Reset artwork fields only for a normal complete rescan.
        if not metadata_only:
            rom_attrs.update(
                {
                    "url_cover": "",
                    "url_screenshots": [],
                    "url_manual": "",
                    "path_cover_s": "",
                    "path_cover_l": "",
                    "path_screenshots": [],
                    "path_manual": "",
                }
            )

    # Determine which metadata sources are available
    available_sources = [
        name
        for name, fields in metadata_handlers.items()
        if fields["handler"].get(fields["id_field"])
    ]

    # Libretro's Named Titles are neither screenshots nor provider-owned media:
    # they use the existing title-screen URL/path contract.  A confirmed
    # Libretro match with no Named Title deliberately clears only its previous
    # title-screen metadata; a failed or absent match leaves prior scan data
    # untouched through the usual update preservation path.
    if libretro_handler_rom.get("libretro_id"):
        title_screens = libretro_handler_rom.get("url_title_screens") or []
        if title_screens:
            rom_attrs["libretro_metadata"] = {
                "title_screen_url": title_screens[0],
                "title_screen_path": (
                    f"{fs_resource_handler.get_media_resources_path(platform.id, rom.id, MetadataMediaType.TITLE_SCREEN)}/title_screen.png"
                ),
            }
        else:
            rom_attrs["libretro_metadata"] = {}

    # Apply metadata priority order
    priority_ordered = get_priority_ordered_metadata_sources(
        available_sources, "metadata"
    )
    # Reverse priority order to apply highest priority last
    for source_name in reversed(priority_ordered):
        handler_data = metadata_handlers[source_name]["handler"]
        _apply_metadata_handler_fields(rom_attrs, handler_data)

    if metadata_only:
        rom_attrs.update(
            {
                "url_cover": rom.url_cover,
                "url_screenshots": rom.url_screenshots,
                "url_manual": rom.url_manual,
                "path_cover_s": rom.path_cover_s,
                "path_cover_l": rom.path_cover_l,
                "path_screenshots": rom.path_screenshots,
                "path_manual": rom.path_manual,
            }
        )

    # Artwork sources are prioritized separately, and each field can carry its
    # own override on top of the shared artwork priority.
    if not metadata_only:
        for field in ["url_cover", "url_screenshots", "url_manual"]:
            priority_ordered_artwork = get_priority_ordered_metadata_sources(
                available_sources, field
            )
            # Reverse priority order to apply highest priority last
            for source_name in reversed(priority_ordered_artwork):
                # Only update fields that have valid values
                field_value = metadata_handlers[source_name]["handler"].get(field)
                if field_value:
                    rom_attrs[field] = field_value

    # Don't overwrite existing base fields on update, unmatched and hashes scans
    if not newly_added and scan_type in (
        ScanType.UNMATCHED,
        ScanType.UPDATE,
        ScanType.HASHES,
    ):
        # A ROM's name defaults to a filename-derived placeholder when first
        # created. Treat that placeholder as "no name" so a freshly matched provider
        # name replaces it (while preserving user-edited names).
        fs_name_no_tags = get_fs_rom_handler().get_file_name_with_no_tags(
            rom_attrs["fs_name"]
        )
        # Both the existing name and the seeded rom_attrs name can hold the
        # placeholder. Discard either when it's a placeholder so the parsed
        # filename fallback can win.
        placeholders = (None, "", rom.fs_name, fs_name_no_tags)
        existing_name = None if rom.name in placeholders else rom.name
        matched_name = rom_attrs.get("name")
        matched_name = None if matched_name in placeholders else matched_name
        rom_attrs.update(
            {
                "name": existing_name or matched_name or fs_name_no_tags or None,
                "summary": rom.summary or rom_attrs.get("summary") or None,
                # Don't overwrite existing manually uploaded cover image
                "url_cover": (
                    rom.url_cover
                    if rom.path_cover_s
                    else rom_attrs.get("url_cover") or None
                ),
                "url_manual": rom.url_manual or rom_attrs.get("url_manual") or None,
                "url_screenshots": rom.url_screenshots
                or rom_attrs.get("url_screenshots")
                or [],
            }
        )

    # Steam scan updates originate from the configured Steam source policy,
    # independently of metadata returned by another provider. Manual matching
    # never enters this application path, so an IGDB external reference cannot
    # become a hidden Steam confirmation there.
    if steam_updates:
        for field in ("steam_id", "steam_metadata", "name", "summary"):
            if field in steam_updates:
                rom_attrs[field] = steam_updates[field]

    # A rehash that no longer matches must drop the previous Hasheous match, or
    # the ROM keeps showing verification flags earned by hashes it no longer has.
    # Only a conclusive lookup clears them, so an unreachable Hasheous can't
    # silently de-verify a library.
    if (
        scan_type == ScanType.HASHES
        and hasheous_lookup_conclusive
        and not hasheous_hash_match.get("hasheous_id")
    ):
        rom_attrs["hasheous_id"] = None
        rom_attrs["hasheous_metadata"] = {}

    # Use PICO-8 cartridge PNG as cover art if no cover is set.
    # PICO-8 .p8.png files are valid PNG images whose visual content is the
    # cartridge label, so the ROM file itself serves as the cover art.
    if (
        not metadata_only
        and not rom_attrs.get("url_cover")
        and not rom_attrs.get("path_cover_s")
    ):
        pico8_url = get_fs_rom_handler().get_pico8_cover_url(
            platform.slug, rom_attrs["fs_name"], rom_attrs["fs_path"]
        )
        if pico8_url:
            rom_attrs["url_cover"] = pico8_url

    # If not found in any metadata source, we return the rom with the default values
    if (
        not rom_attrs.get("igdb_id")
        and not rom_attrs.get("moby_id")
        and not rom_attrs.get("ss_id")
        and not rom_attrs.get("ra_id")
        and not rom_attrs.get("launchbox_id")
        and not rom_attrs.get("hasheous_id")
        and not rom_attrs.get("flashpoint_id")
        and not rom_attrs.get("hltb_id")
        and not rom_attrs.get("gamelist_id")
        and not rom_attrs.get("steam_id")
    ):
        log.warning(
            f"{hl(rom_attrs['fs_name'])} not identified {emoji.EMOJI_CROSS_MARK}",
            extra=LOGGER_MODULE_NAME,
        )
        unidentified = Rom(**rom_attrs)
        transfer_scan_decision_attribution(rom, unidentified)
        preserve_current_scan_media(unidentified)
        return metadata_handlers, unidentified

    return metadata_handlers, None
