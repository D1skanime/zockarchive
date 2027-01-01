from __future__ import annotations

import socketio  # type: ignore
from httpx import DecodingError, TransportError

from endpoints.sockets.scan_media import _emit_scanning_rom, _enrich_pc_dlc_from_igdb
from endpoints.sockets.scan_runtime import ScanStats
from handler.database import db_rom_handler
from handler.filesystem import fs_resource_handler
from handler.filesystem.scan_media_inventory import ScanMediaInventory
from handler.filesystem.scan_media_publication import (
    ScanMediaBatch,
    publish_rom_resources,
)
from handler.metadata.base_handler import UniversalPlatformSlug as UPS
from handler.metadata.provider_media_projection import (
    launchbox_provider_media,
    libretro_provider_media,
    provider_response_matches_id,
    screenscraper_provider_media,
)
from handler.metadata.rom_media import (
    ProviderMediaOperationError,
    provider_media_outcome_counts,
    refresh_provider_media_inventories,
    retain_provider_media_inventory,
    retained_provider_media_inventories,
)
from handler.metadata.ss_handler import add_ss_auth_to_url, get_preferred_media_types
from handler.scan_handler import (
    MetadataSource,
    ScanType,
    process_pc_automation_after_scan,
)
from handler.scan_identification_completion import record_identification_completion
from logger.logger import log
from models.platform import Platform
from models.rom import Rom


async def publish_identified_rom_media(
    *,
    platform: Platform,
    scanned_rom: Rom,
    catalog_rom: Rom,
    previous_rom: Rom,
    scan_type: ScanType,
    metadata_sources: list[str],
    metadata_only: bool,
    newly_added: bool,
    socket_manager: socketio.AsyncRedisManager,
    scan_stats: ScanStats,
) -> None:
    """Continue a completed identification without opening another scan lifecycle."""
    media_outcome_codes: set[str] = set()
    media_failed = False
    if (
        not metadata_only
        and platform.slug == UPS.WIN
        and isinstance(catalog_rom.igdb_metadata, dict)
    ):
        enriched_parent = db_rom_handler.apply_pc_igdb_enrichment(
            catalog_rom.id,
            catalog_rom.updated_at,
            {
                "igdb_id": catalog_rom.igdb_id,
                "name": catalog_rom.name,
                "summary": catalog_rom.summary,
                "igdb_metadata": catalog_rom.igdb_metadata,
            },
        )
        if enriched_parent is not None:
            catalog_rom = enriched_parent
            refreshed_rom = db_rom_handler.get_physical_rom(catalog_rom.id)
            if refreshed_rom is not None:
                catalog_rom = refreshed_rom
        scan_target = db_rom_handler.get_physical_rom(catalog_rom.id)
        if scan_target is not None:
            for component in scan_target.components:
                await _enrich_pc_dlc_from_igdb(scan_target, component)

    if scan_type == ScanType.HASHES or metadata_only:
        from handler.scan_metadata_result import record_media_publication_outcome

        record_media_publication_outcome(
            scanned_rom, {"state": "not_attempted", "outcome_codes": []}
        )
        record_identification_completion(catalog_rom)
        return

    try:
        await publish_rom_resources(
            fs_resource_handler,
            catalog_rom,
            previous_rom,
            complete=scan_type == ScanType.COMPLETE,
        )
    except (ValueError, OSError, TransportError, DecodingError) as error:
        media_failed = True
        media_outcome_codes.add("resource_publication_failed")
        log.warning(
            "Scan resource replacement retained prior references (%s)",
            type(error).__name__,
        )
    catalog_rom = db_rom_handler.get_physical_rom(catalog_rom.id)
    if catalog_rom is None:
        raise ValueError("Scan catalog target disappeared")
    catalog_rom = _retain_identified_provider_media(
        catalog_rom, scanned_rom, metadata_sources
    )
    media_expected_version = catalog_rom.updated_at
    inventories = retained_provider_media_inventories(catalog_rom)
    if inventories:
        try:
            refreshed_rom, media_failures, media_outcomes = (
                await refresh_provider_media_inventories(
                    catalog_rom, media_expected_version, inventories
                )
            )
            catalog_rom = refreshed_rom
            if media_outcomes:
                from handler.scan_identification_completion import (
                    add_identification_media_counts,
                )

                add_identification_media_counts(
                    provider_media_outcome_counts(media_outcomes)
                )
                media_outcome_codes.update(
                    outcome.outcome for outcome in media_outcomes if outcome.outcome
                )
                await scan_stats.increment(
                    socket_manager=socket_manager,
                    **provider_media_outcome_counts(media_outcomes),
                )
            for failure in media_failures:
                log.warning(
                    "Provider media item failed for ROM %s (%s/%s): %s",
                    catalog_rom.id,
                    failure.role.value,
                    failure.provider_media_id,
                    failure.reason,
                )
        except ProviderMediaOperationError as exc:
            media_failed = True
            media_outcome_codes.add("provider_media_refresh_failed")
            log.warning(
                "Provider media catalog refresh failed for ROM %s (%s)",
                catalog_rom.id,
                exc.stage,
            )
        except (ValueError, OSError, TransportError, DecodingError) as exc:
            media_failed = True
            media_outcome_codes.add("provider_media_refresh_failed")
            log.warning(
                "Provider media catalog refresh failed for ROM %s: %s",
                catalog_rom.id,
                exc,
            )

    pending = getattr(scanned_rom, "_pending_scan_media", {})
    for source, field in (
        (MetadataSource.SS, "ss_metadata"),
        (MetadataSource.GAMELIST, "gamelist_metadata"),
        (MetadataSource.LAUNCHBOX, "launchbox_metadata"),
        (MetadataSource.LIBRETRO, "libretro_metadata"),
    ):
        if source not in metadata_sources:
            continue
        desired = pending.get(field, {})
        for media_type in get_preferred_media_types():
            key = f"{media_type.value}_path"
            path, url = desired.get(key), desired.get(f"{media_type.value}_url")
            if not path or not url:
                continue
            try:
                with ScanMediaBatch(
                    catalog_rom.id, platform.id, fs_resource_handler.storage
                ) as unit:
                    generated = await fs_resource_handler.store_media_file(
                        add_ss_auth_to_url(url), path
                    )

                    def associate_special(
                        session, field=field, key=key, generated=generated
                    ):
                        current = db_rom_handler.get_physical_rom(
                            catalog_rom.id, session=session
                        )
                        metadata = dict(getattr(current, field) or {})
                        metadata[key] = generated
                        return db_rom_handler.update_rom(
                            current.id, {field: metadata}, session=session
                        )

                    unit.publish_and_associate(associate_special)
            except (ValueError, OSError, TransportError, DecodingError) as error:
                media_failed = True
                media_outcome_codes.add("special_media_publication_failed")
                log.warning(
                    "Scan special media retained prior reference (%s)",
                    type(error).__name__,
                )

    if MetadataSource.RA in metadata_sources and "achievements" in pending.get(
        "ra_metadata", {}
    ):
        from copy import deepcopy

        try:
            achievements = deepcopy(pending["ra_metadata"]["achievements"])
            output_limit = sum(
                bool(item.get("badge_url" + suffix) and item.get("badge_path" + suffix))
                for item in achievements
                for suffix in ("", "_lock")
            )
            with ScanMediaInventory(
                catalog_rom.id,
                platform.id,
                fs_resource_handler.storage,
                output_limit=output_limit,
            ) as unit:
                for achievement in achievements:
                    for suffix in ("", "_lock"):
                        url, path = achievement.get(
                            "badge_url" + suffix
                        ), achievement.get("badge_path" + suffix)
                        if url and path:
                            achievement["badge_path" + suffix] = (
                                await fs_resource_handler.store_ra_badge(url, path)
                            )

                def associate_badges(session):
                    current = db_rom_handler.get_physical_rom(
                        catalog_rom.id, session=session
                    )
                    metadata = deepcopy(current.ra_metadata or {})
                    metadata["achievements"] = achievements
                    return db_rom_handler.update_rom(
                        current.id, {"ra_metadata": metadata}, session=session
                    )

                unit.publish_and_associate(associate_badges)
        except (ValueError, OSError, TransportError, DecodingError) as error:
            media_failed = True
            media_outcome_codes.add("badge_media_publication_failed")
            log.warning(
                "Scan badges retained prior references (%s)", type(error).__name__
            )
    from handler.scan_metadata_result import record_media_publication_outcome

    record_media_publication_outcome(
        scanned_rom,
        {
            "state": (
                "failed"
                if media_failed
                else "published" if media_outcome_codes else "not_attempted"
            ),
            "outcome_codes": sorted(media_outcome_codes)[:12],
        },
    )
    await _emit_scanning_rom(socket_manager, catalog_rom)

    from handler.scan_pc_automation_observation import observe_pc_automation

    await observe_pc_automation(
        process_pc_automation_after_scan,
        platform,
        scanned_rom,
        catalog_rom,
        newly_added,
        selected=MetadataSource.STEAM in metadata_sources,
        completed=record_identification_completion,
    )


def _retain_identified_provider_media(
    catalog_rom: Rom, scanned_rom: Rom, metadata_sources: list[str]
) -> Rom:
    """Persist role-correct media from confirmed normal-scan provider responses."""
    data: dict[str, object] = {"igdb_metadata": dict(catalog_rom.igdb_metadata or {})}
    projections = (
        (
            MetadataSource.SS,
            "ss_id",
            catalog_rom.ss_id,
            screenscraper_provider_media,
        ),
        (
            MetadataSource.LAUNCHBOX,
            "launchbox_id",
            catalog_rom.launchbox_id,
            launchbox_provider_media,
        ),
        (
            MetadataSource.LIBRETRO,
            "libretro_id",
            catalog_rom.libretro_id,
            libretro_provider_media,
        ),
    )
    for provider, identifier, expected_id, projector in projections:
        if provider not in metadata_sources:
            continue
        if not provider_response_matches_id(scanned_rom, identifier, expected_id):
            continue
        retain_provider_media_inventory(data, provider, projector(scanned_rom))
    if data["igdb_metadata"] == catalog_rom.igdb_metadata:
        return catalog_rom
    updated = db_rom_handler.update_rom(
        catalog_rom.id, {"igdb_metadata": data["igdb_metadata"]}
    )
    return updated or catalog_rom
