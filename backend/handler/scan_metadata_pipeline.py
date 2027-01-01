import asyncio
import sys
from types import SimpleNamespace
from typing import Any

import socketio  # type: ignore

from endpoints.responses.rom import SimpleRomSchema
from handler.database import (
    db_download_manifest_handler,
    db_metadata_catalog_handler,
    db_rom_handler,
)
from handler.database.download_source_evidence_preparation import (
    prepare_scanned_source_evidence,
    reusable_component_member_hashes,
)
from handler.database.scan_write_fence import (
    require_scan_write_context,
)
from handler.filesystem import fs_resource_handler, get_fs_rom_handler
from handler.filesystem.roms_handler import FSRom
from handler.filesystem.scan_media_publication import (
    ScanMediaBatch,
)
from handler.metadata import (
    meta_hasheous_handler,
    meta_playmatch_handler,
)
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.hasheous_handler import HASHEOUS_PLATFORM_LIST, HasheousRom
from handler.metadata.playmatch_handler import (
    PLAYMATCH_SUPPORTED_SOURCES,
    PlaymatchRomMatch,
)
from handler.scan_folder_download import reconcile_scanned_shared_download_inventory
from handler.scan_metadata_context import prepare_scan_metadata_context
from handler.scan_metadata_discovery import auto_link_pc_dlc_components
from handler.scan_types import MetadataSource, ScanType
from logger.logger import log
from models.platform import Platform
from models.rom import Rom, RomComponentKind
from utils.scan_provider_observation import mark_provider_invoked

LOGGER_MODULE_NAME = {"module_name": "scan"}


async def scan_rom(
    scan_type: ScanType,
    platform: Platform,
    rom: Rom,
    fs_rom: FSRom,
    metadata_sources: list[str],
    newly_added: bool,
    launchbox_remote_enabled: bool = True,
    playmatch_enabled: bool = True,
    metadata_locale: str | None = None,
    socket_manager: socketio.AsyncRedisManager | None = None,
    metadata_only: bool = False,
) -> Rom:
    require_scan_write_context()
    prepared_context = await prepare_scan_metadata_context(
        scan_type=scan_type,
        platform=platform,
        rom=rom,
        fs_rom=fs_rom,
        newly_added=newly_added,
        metadata_only=metadata_only,
    )
    rom_attrs = prepared_context.rom_attrs
    get_match_files = prepared_context.get_match_files
    ps3_title_id = prepared_context.ps3_title_id
    quick = prepared_context.quick

    async def fetch_playmatch_hash_match() -> PlaymatchRomMatch:
        if (
            meta_playmatch_handler.is_enabled()
            and MetadataSource.PLAYMATCH in metadata_sources
            and (
                metadata_only
                or any(PLAYMATCH_SUPPORTED_SOURCES.intersection(metadata_sources))
            )
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or scan_type == ScanType.UPDATE
                or scan_type == ScanType.UNMATCHED
            )
        ):
            mark_provider_invoked(meta_playmatch_handler.is_enabled())
            return await meta_playmatch_handler.lookup_rom(get_match_files())

        return PlaymatchRomMatch(
            igdb_id=None,
            moby_id=None,
            ss_id=None,
            launchbox_id=None,
            sgdb_id=None,
            ra_id=None,
            hasheous_id=None,
            tgdb_id=None,
            flashpoint_id=None,
            hltb_id=None,
            libretro_id=None,
            gamelist_id=None,
        )

    async def fetch_hasheous_hash_match() -> tuple[HasheousRom, bool]:
        if (
            MetadataSource.HASHEOUS in metadata_sources
            and platform.hasheous_id
            and (
                newly_added
                or scan_type == ScanType.COMPLETE
                or scan_type == ScanType.HASHES
                or (scan_type == ScanType.UPDATE and rom.hasheous_id)
                or (
                    scan_type == ScanType.UNMATCHED
                    and (not rom.hasheous_id or not rom.hasheous_metadata)
                    and rom.platform_slug in HASHEOUS_PLATFORM_LIST
                )
            )
        ):
            mark_provider_invoked(meta_hasheous_handler.is_enabled())
            return await meta_hasheous_handler.lookup_rom(
                platform.slug, get_match_files()
            )

        return (
            HasheousRom(hasheous_id=None, igdb_id=None, tgdb_id=None, ra_id=None),
            False,
        )

    _added_rom = db_rom_handler.add_rom(Rom(**rom_attrs))
    # Local catalog identity is consulted before any optional network provider.
    # It can only add an exact existing identifier match and never creates ROMs.
    db_metadata_catalog_handler.link_scanned_rom_if_unique(_added_rom.id, platform.slug)
    _added_rom.is_identifying = True
    if socket_manager:
        await socket_manager.emit(
            "scan:scanning_rom",
            {
                **SimpleRomSchema.from_orm_with_factory(_added_rom).model_dump(
                    exclude={
                        "created_at",
                        "updated_at",
                        "rom_user",
                        "last_modified",
                        "files",
                        "sibling_roms",
                    }
                ),
            },
        )

    if (
        not metadata_only
        and quick is None
        and platform.slug == UPS.WIN
        and fs_rom["nested"]
    ):
        try:
            inventory = await get_fs_rom_handler().get_pc_inventory(_added_rom)
            reusable_hashes = reusable_component_member_hashes(
                _added_rom.id, inventory.observations
            )
            pc_components = await get_fs_rom_handler().get_pc_components(
                _added_rom, inventory=inventory, reusable_hashes=reusable_hashes
            )
            unresolved_count = 0
            for component in pc_components:
                if (
                    component.kind == RomComponentKind.UNRESOLVED
                    and unresolved_count < 25
                ):
                    log.warning(
                        f"unresolved PC component layout: {component.relative_path}",
                        extra=LOGGER_MODULE_NAME,
                    )
                    unresolved_count += 1
            with ScanMediaBatch(
                _added_rom.id, _added_rom.platform_id, fs_resource_handler.storage
            ) as unit:
                synced_components = unit.publish_and_associate(
                    lambda session: db_rom_handler.sync_rom_components(
                        _added_rom.id, pc_components, session=session
                    )
                )
            # Link only the cached exact IGDB relation before provider refresh clears metadata.
            auto_link_pc_dlc_components(rom, synced_components)
            await asyncio.to_thread(
                prepare_scanned_source_evidence,
                db_download_manifest_handler,
                _added_rom.id,
            )
            if (rom := db_rom_handler.get_physical_rom(rom.id)) is None:
                raise ValueError("scan_media_catalog_missing")
        except (OSError, ValueError) as exc:
            log.warning(
                "Failed to reconcile PC components for %s: %s",
                _added_rom.fs_name,
                exc,
                extra=LOGGER_MODULE_NAME,
            )
    await reconcile_scanned_shared_download_inventory(
        _added_rom,
        platform.slug,
        (metadata_only, quick is not None, scan_type),
        fs_resource_handler.storage,
    )
    from handler.scan_metadata_result import (
        record_provider_result,
        resolve_provider_fetch,
    )

    playmatch_fallback = PlaymatchRomMatch(
        igdb_id=None,
        moby_id=None,
        ss_id=None,
        launchbox_id=None,
        sgdb_id=None,
        ra_id=None,
        hasheous_id=None,
        tgdb_id=None,
        flashpoint_id=None,
        hltb_id=None,
        libretro_id=None,
        gamelist_id=None,
    )
    (
        playmatch_hash_match,
        (hasheous_hash_match, hasheous_lookup_conclusive),
    ) = await asyncio.gather(
        resolve_provider_fetch(
            MetadataSource.PLAYMATCH,
            fetch_playmatch_hash_match(),
            fs_rom["fs_name"],
            playmatch_fallback,
            selected=MetadataSource.PLAYMATCH in metadata_sources,
        ),
        resolve_provider_fetch(
            MetadataSource.HASHEOUS,
            fetch_hasheous_hash_match(),
            fs_rom["fs_name"],
            (
                HasheousRom(hasheous_id=None, igdb_id=None, tgdb_id=None, ra_id=None),
                False,
            ),
            selected=MetadataSource.HASHEOUS in metadata_sources,
        ),
    )
    if MetadataSource.PLAYMATCH in metadata_sources:
        record_provider_result(
            MetadataSource.PLAYMATCH,
            fs_rom["fs_name"],
            rom=rom,
            files=get_match_files(),
        )

    from handler.scan_metadata_primary_providers import primary_provider_fetches

    primary_fetches = await primary_provider_fetches(
        SimpleNamespace(
            metadata_sources=metadata_sources,
            platform=platform,
            rom=rom,
            rom_attrs=rom_attrs,
            scan_type=scan_type,
            newly_added=newly_added,
            get_match_files=get_match_files,
            learning_decision=prepared_context.learning_decision,
        ),
        playmatch_hash_match,
        hasheous_hash_match,
        sys.modules[__name__],
    )

    from handler.scan_metadata_secondary_providers import secondary_provider_fetches

    secondary_fetches = await secondary_provider_fetches(
        SimpleNamespace(
            metadata_sources=metadata_sources,
            platform=platform,
            rom=rom,
            rom_attrs=rom_attrs,
            scan_type=scan_type,
            newly_added=newly_added,
            get_match_files=get_match_files,
            metadata_locale=metadata_locale,
            launchbox_remote_enabled=launchbox_remote_enabled,
            ps3_title_id=ps3_title_id,
            fs_rom=fs_rom,
            learning_decision=prepared_context.learning_decision,
        ),
        playmatch_hash_match,
        hasheous_hash_match,
        sys.modules[__name__],
    )

    # Run metadata fetches concurrently. One provider raising must not discard the
    # others' results for this ROM, so each failure falls back to an empty match.
    provider_fetches: tuple[tuple[Any, Any], ...] = (
        primary_fetches[0],
        primary_fetches[1],
        secondary_fetches[0],
        secondary_fetches[1],
        secondary_fetches[2],
        secondary_fetches[3],
        primary_fetches[2],
        primary_fetches[3],
        primary_fetches[4],
        primary_fetches[5],
        secondary_fetches[4],
    )
    from handler.scan_provider_execution import gather_provider_results

    providers = (
        MetadataSource.IGDB,
        MetadataSource.MOBY,
        MetadataSource.SS,
        MetadataSource.RA,
        MetadataSource.LAUNCHBOX,
        MetadataSource.HASHEOUS,
        MetadataSource.FLASHPOINT,
        MetadataSource.HLTB,
        MetadataSource.GAMELIST,
        MetadataSource.LIBRETRO,
        MetadataSource.STEAM,
    )
    resolved = await gather_provider_results(
        providers,
        provider_fetches,
        fs_rom["fs_name"],
        metadata_sources,
        rom=rom,
        files=get_match_files(),
    )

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

    from handler.scan_metadata_application import apply_provider_metadata

    metadata_handlers, unidentified = apply_provider_metadata(
        SimpleNamespace(
            rom_attrs=rom_attrs,
            rom=rom,
            platform=platform,
            metadata_sources=metadata_sources,
            scan_type=scan_type,
            newly_added=newly_added,
            metadata_only=metadata_only,
            hasheous_lookup_conclusive=hasheous_lookup_conclusive,
            hasheous_hash_match=hasheous_hash_match,
        ),
        resolved,
        sys.modules[__name__],
    )
    if unidentified is not None:
        return unidentified

    from handler.scan_metadata_finalize import finalize_metadata_scan

    scanned_rom = await finalize_metadata_scan(
        SimpleNamespace(
            rom_attrs=rom_attrs,
            rom=rom,
            fs_rom=fs_rom,
            platform=platform,
            metadata_sources=metadata_sources,
            scan_type=scan_type,
            newly_added=newly_added,
            metadata_only=metadata_only,
            playmatch_hash_match=playmatch_hash_match,
            get_match_files=get_match_files,
            resolve_provider_fetch=resolve_provider_fetch,
            record_provider_result=record_provider_result,
        ),
        resolved,
        metadata_handlers,
        sys.modules[__name__],
    )
    # The first local lookup avoids unnecessary provider work when inventory
    # already has an exact identifier. Provider enrichment can add a new exact
    # identifier, so consult the same conservative link policy once more after
    # its durable result is applied. Existing accepted/rejected manual links win.
    db_metadata_catalog_handler.link_scanned_rom_if_unique(
        scanned_rom.id, platform.slug
    )
    refreshed_rom = db_rom_handler.get_physical_rom(scanned_rom.id)
    if refreshed_rom is not None:
        for component in refreshed_rom.components:
            db_metadata_catalog_handler.link_scanned_component_if_unique(
                component.id, platform.slug
            )
    return scanned_rom
