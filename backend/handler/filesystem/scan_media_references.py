"""Reconcile durable catalog media references during a scan write."""

from copy import deepcopy
from types import SimpleNamespace

from decorators.database import begin_session


def preserve_scan_media_references(scanned, previous):
    """Keep owned paths until the scan batch can replace or clear them safely."""

    def retain(value, old):
        if isinstance(value, dict):
            result = dict(value)
            for key in set(result) | set(old if isinstance(old, dict) else {}):
                prior = old.get(key) if isinstance(old, dict) else None
                if key.endswith("_path") or key.startswith("badge_path"):
                    result[key] = prior
                elif isinstance(result.get(key), (dict, list)):
                    result[key] = retain(result[key], prior)
            return result
        if isinstance(value, list):
            prior = {
                item.get("id"): item for item in old or [] if isinstance(item, dict)
            }
            return [
                (
                    retain(item, prior.get(item.get("id"), {}))
                    if isinstance(item, dict)
                    else item
                )
                for item in value
            ]
        return value

    scanned._pending_scan_media = {}
    clear_fields = set(getattr(scanned, "_clear_scan_media_fields", set()))
    for field in (
        "ss_metadata",
        "gamelist_metadata",
        "launchbox_metadata",
        "libretro_metadata",
        "ra_metadata",
    ):
        wanted = deepcopy(getattr(scanned, field) or {})
        scanned._pending_scan_media[field] = wanted
        prior = getattr(previous, field) or {}
        held = (
            {}
            if field in clear_fields
            else retain(wanted, prior) if wanted else deepcopy(prior)
        )
        if field == "ra_metadata" and prior.get("achievements"):
            held["achievements"] = deepcopy(prior["achievements"])
        setattr(scanned, field, held)
    for field in ("path_cover_s", "path_cover_l", "path_manual", "path_screenshots"):
        setattr(scanned, field, deepcopy(getattr(previous, field)))


@begin_session
def preserve_current_scan_media(scanned, *, session=None):
    """Read the locked catalog snapshot before applying scan media changes."""
    from handler.database import db_rom_handler

    snapshot = db_rom_handler.locked_scan_media_references(
        scanned.id, snapshot=True, session=session
    )
    current = SimpleNamespace(**snapshot) if snapshot is not None else None
    if current is None:
        raise ValueError("scan_media_catalog_missing")
    pending = getattr(scanned, "_pending_scan_media", None)
    preserve_scan_media_references(scanned, current)
    if pending is not None:
        scanned._pending_scan_media = pending
    return scanned


def _scan_merge_read_committed(func):
    func._read_committed_when = lambda args, kwargs: True
    return func


@begin_session
@_scan_merge_read_committed
def merge_scan_rom(scanned, *, session=None):
    """Persist a scan while retaining the established batch cleanup lifecycle."""
    from handler.database import db_rom_handler
    from handler.database.catalog_platform_fence import lock_catalog_roms_platforms
    from handler.scan_folder_write_guard import has_folder_write_guard

    if not has_folder_write_guard():
        from handler.database.catalog_owner_source import lock_owner_sources

        lock_owner_sources(session, (scanned.id,))

    lock_catalog_roms_platforms(session, (scanned.id,), (scanned.platform_id,))
    preserve_current_scan_media(scanned, session=session)
    # An explicitly confirmed empty special-media response must be associated
    # under the same scan batch as its prior reference. This leaves cleanup of
    # the old owned path to the established cleanup-intent lifecycle instead
    # of restoring a stale title screen or deleting it out of band.
    if getattr(scanned, "_clear_scan_media_fields", None):
        from handler.filesystem import fs_resource_handler
        from handler.filesystem.scan_media_publication import ScanMediaBatch

        with ScanMediaBatch(
            scanned.id, scanned.platform_id, fs_resource_handler.storage
        ) as unit:
            return unit.publish_and_associate(
                lambda transaction: db_rom_handler.add_rom(
                    scanned, session=transaction
                ),
                session=session,
            )
    return db_rom_handler.add_rom(scanned, session=session)


def _prior_paths(value, root, depth=0):
    if depth > 64:
        raise ValueError("scan_media_reference_limit")
    if isinstance(value, str) and value.startswith(root + "/"):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from _prior_paths(child, root, depth + 1)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _prior_paths(child, root, depth + 1)
