"""Explicit provider-media discovery for the parent owned-media catalog.

This module deliberately consumes persisted provider media only.  It never
starts a scan and it never grants filesystem authority.
"""

from contextlib import nullcontext
from dataclasses import dataclass
from hashlib import sha256
from pathlib import PurePosixPath
from secrets import token_bytes
from typing import Callable, cast
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from fastapi import status

from handler.database import (
    db_provider_media_inventory_handler,
    db_rom_handler,
)
from handler.database.provider_media_inventory import (
    admit_provider_media_by_role,
    admit_provider_media_candidates,
)
from handler.database.provider_media_suppression import candidate_key
from handler.database.scan_write_fence import current_scan_write_context
from handler.filesystem import fs_resource_handler
from handler.filesystem.scan_media_publication import ScanMediaBatch
from handler.metadata.igdb_contracts import IGDBRom
from models.rom import Rom, RomOwnedMediaRole, derive_owned_media_display_label
from utils.context import ctx_httpx_client

_MAX_PROVIDER_MEDIA_PER_ROLE = 10
_IMAGE_LIMIT = 10 * 1024 * 1024
_PROVIDER_MEDIA_KEYS = (
    "url_covers",
    "url_screenshots",
    "url_artworks",
    "url_logos",
)
_PROVIDER_INVENTORIES_KEY = "provider_media_inventories"


@dataclass(frozen=True, slots=True)
class ProviderMediaCandidate:
    provider: str
    provider_media_id: str
    role: RomOwnedMediaRole
    url: str
    display_label: str


@dataclass(frozen=True, slots=True)
class ProviderMediaFailure:
    """A single media item that could not be persisted during a refresh."""

    provider_media_id: str
    role: RomOwnedMediaRole
    stage: str
    reason: str


class ProviderMediaOperationError(ValueError):
    """Classify a bounded provider-media operation without exposing its transport."""

    def __init__(self, stage: str, reason: str):
        super().__init__(reason)
        self.stage = stage


def _normalization_failure(
    provider: str, role: RomOwnedMediaRole
) -> ProviderMediaFailure:
    return ProviderMediaFailure(
        provider, role, "normalization", "Invalid provider media"
    )


def normalize_provider_url(value: str) -> str:
    """Normalize an HTTPS URL to the stable identity used for refreshes."""
    parsed = urlsplit(value)
    if parsed.scheme.lower() != "https" or not parsed.netloc or parsed.username:
        raise ValueError("Provider media must use HTTPS")
    path = parsed.path or "/"
    query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
    return urlunsplit(("https", parsed.netloc.lower(), path, query, ""))


def _candidate(
    provider: str, value: object, role: RomOwnedMediaRole
) -> ProviderMediaCandidate:
    if isinstance(value, dict):
        raw_url = value.get("url")
        native_id = value.get("id")
    else:
        raw_url = value
        native_id = None
    if not isinstance(raw_url, str):
        raise ValueError("Provider media URL is invalid")
    url = normalize_provider_url(raw_url)
    identity = (
        str(native_id)
        if native_id not in (None, "")
        else f"url-sha256:{sha256(url.encode()).hexdigest()}"
    )
    label = derive_owned_media_display_label(
        PurePosixPath(urlsplit(url).path).name or "provider-media"
    )
    return ProviderMediaCandidate(provider, identity[:450], role, url, label)


def discover_provider_media(
    provider: str, media: dict[str, object]
) -> tuple[list[ProviderMediaCandidate], list[ProviderMediaFailure]]:
    """Return the complete persisted role-preserving provider inventory."""
    if not provider or len(provider) > 100:
        raise ValueError("Provider is invalid")
    candidates: list[ProviderMediaCandidate] = []
    failures: list[ProviderMediaFailure] = []
    for key, role in (
        ("url_covers", RomOwnedMediaRole.COVER),
        ("url_screenshots", RomOwnedMediaRole.SCREENSHOT),
        ("url_artworks", RomOwnedMediaRole.ARTWORK),
        ("url_logos", RomOwnedMediaRole.LOGO),
    ):
        values = media.get(key, [])
        if not isinstance(values, list):
            failures.append(_normalization_failure(provider, role))
            continue
        for value in values:
            try:
                candidates.append(_candidate(provider, value, role))
            except ValueError:
                failures.append(_normalization_failure(provider, role))
    return candidates, failures


def _provider_value(provider_rom: IGDBRom | Rom, key: str, default: object) -> object:
    if isinstance(provider_rom, dict):
        return provider_rom.get(key, default)
    return getattr(provider_rom, key, default)


def retain_igdb_media(
    cleaned_data: dict[str, object], igdb_rom: IGDBRom | Rom
) -> dict[str, object]:
    """Persist the complete IGDB image inventory for later owned-media refreshes."""
    metadata = _provider_value(igdb_rom, "igdb_metadata", None)
    existing_media = (
        metadata.get("provider_media") if isinstance(metadata, dict) else None
    )
    artwork_values = _provider_value(igdb_rom, "url_artworks", [])
    artwork_urls = list(artwork_values) if isinstance(artwork_values, list) else []
    cover_url = _provider_value(igdb_rom, "url_cover", None)
    screenshot_values = _provider_value(igdb_rom, "url_screenshots", [])
    screenshot_urls = (
        list(screenshot_values) if isinstance(screenshot_values, list) else []
    )
    media: dict[str, object] = {
        "url_covers": [cover_url] if cover_url else [],
        "url_screenshots": [url for url in screenshot_urls if url not in artwork_urls],
        "url_artworks": artwork_urls,
    }
    if isinstance(existing_media, dict):
        # The normalized IGDB response carries the provider-native image IDs.
        # Keep that inventory instead of reducing suppression identity to URLs.
        media = {}
        for key in _PROVIDER_MEDIA_KEYS:
            values = existing_media.get(key, [])
            media[key] = list(values) if isinstance(values, list) else []
    existing_metadata = cleaned_data.get("igdb_metadata")
    retained_metadata = (
        dict(existing_metadata) if isinstance(existing_metadata, dict) else {}
    )
    retained_metadata["provider_media"] = media
    cleaned_data["igdb_metadata"] = retained_metadata
    return media


def retain_provider_media_inventory(
    cleaned_data: dict[str, object], provider: str, media: dict[str, object]
) -> dict[str, object]:
    """Persist one actual-origin inventory without changing another provider's rows."""
    existing_metadata = cleaned_data.get("igdb_metadata")
    metadata = dict(existing_metadata) if isinstance(existing_metadata, dict) else {}
    raw_inventories = metadata.get(_PROVIDER_INVENTORIES_KEY)
    inventories = dict(raw_inventories) if isinstance(raw_inventories, dict) else {}
    legacy_igdb = metadata.get("provider_media")
    if "igdb" not in inventories and isinstance(legacy_igdb, dict):
        inventories["igdb"] = legacy_igdb
    inventories[provider] = dict(media)
    metadata[_PROVIDER_INVENTORIES_KEY] = inventories
    cleaned_data["igdb_metadata"] = metadata
    return inventories[provider]


async def publish_igdb(rom: Rom, media: dict[str, object] | None) -> Rom:
    """Publish retained manual-IGDB media without replacing user choices."""
    if media is None:
        return rom
    try:
        refreshed_rom, failures = await refresh_provider_owned_media(
            rom, rom.updated_at, "igdb", media
        )
    except ProviderMediaOperationError:
        raise
    except (ValueError, OSError) as exc:
        raise ProviderMediaOperationError(
            "publication", "Provider media could not be published"
        ) from exc
    if failures:
        failure = failures[0]
        raise ProviderMediaOperationError(
            failure.stage, "Provider media could not be published"
        )
    return refreshed_rom


async def _download_provider_image(
    rom, candidate: ProviderMediaCandidate
) -> tuple[str, str]:
    client = ctx_httpx_client.get()
    try:
        async with client.stream("GET", candidate.url, timeout=30) as response:
            if response.status_code != status.HTTP_200_OK:
                raise ProviderMediaOperationError(
                    "download", "Provider media could not be downloaded"
                )
            chunks: list[bytes] = []
            total = 0
            async for chunk in response.aiter_bytes():
                total += len(chunk)
                if total > _IMAGE_LIMIT:
                    raise ProviderMediaOperationError(
                        "download", "Provider media exceeds the 10 MiB limit"
                    )
                chunks.append(chunk)
    except httpx.RequestError as exc:
        raise ProviderMediaOperationError(
            "download", "Provider media could not be downloaded"
        ) from exc
    try:
        return await fs_resource_handler.store_owned_media_image(
            rom, candidate.role, b"".join(chunks)
        )
    except (ValueError, OSError) as exc:
        raise ProviderMediaOperationError("storage", str(exc)) from exc


def persisted_provider_media(rom, provider: str) -> dict[str, object]:
    """Return the retained provider inventory needed by later media refreshes."""
    metadata = getattr(rom, f"{provider}_metadata", None)
    if isinstance(metadata, dict):
        source = metadata.get("provider_media")
        if isinstance(source, dict):
            return source
    original_cover = getattr(rom, "original_cover_url", None) or rom.url_cover
    return {
        "url_covers": [original_cover] if original_cover else [],
        "url_screenshots": rom.url_screenshots or [],
        "url_artworks": [],
    }


def retained_provider_media(rom, provider: str) -> dict[str, object] | None:
    """Read an explicit provider snapshot without falling back to legacy URLs."""
    metadata = getattr(rom, f"{provider}_metadata", None)
    if provider != "igdb":
        metadata = getattr(rom, "igdb_metadata", None)
    if not isinstance(metadata, dict):
        return None
    inventories = metadata.get(_PROVIDER_INVENTORIES_KEY)
    if isinstance(inventories, dict):
        source = inventories.get(provider)
        if isinstance(source, dict):
            return source
    source = metadata.get("provider_media")
    return source if provider == "igdb" and isinstance(source, dict) else None


def retained_provider_media_inventories(rom) -> dict[str, dict[str, object]]:
    """Return every persisted provider inventory keyed by its actual origin."""
    metadata = getattr(rom, "igdb_metadata", None)
    inventories: dict[str, dict[str, object]] = {}
    if isinstance(metadata, dict):
        source = metadata.get(_PROVIDER_INVENTORIES_KEY)
        if isinstance(source, dict):
            inventories = {
                provider: values
                for provider, values in source.items()
                if isinstance(provider, str) and isinstance(values, dict)
            }
        legacy = metadata.get("provider_media")
        if "igdb" not in inventories and isinstance(legacy, dict):
            inventories["igdb"] = legacy
    return inventories


async def prepare_provider_media_refresh(rom, expected_version):
    """Persist the current explicit IGDB snapshot without retiring owned media.

    A confirmed empty provider snapshot replaces stale provider metadata only.
    It deliberately never retires rows, placements, cover selection, uploads,
    or suppression records. A lookup failure leaves the prior snapshot intact.
    """
    inventories = retained_provider_media_inventories(rom)
    data: dict[str, object] = {"igdb_metadata": dict(rom.igdb_metadata or {})}
    if rom.igdb_id:
        from handler.metadata import meta_igdb_handler

        try:
            igdb_rom = await meta_igdb_handler.get_rom_by_id(rom, rom.igdb_id)
        except httpx.RequestError as exc:
            raise ProviderMediaOperationError(
                "lookup", "Provider catalog could not be retrieved"
            ) from exc
        if not igdb_rom.get("igdb_id"):
            raise ProviderMediaOperationError(
                "lookup", "Provider catalog was not found"
            )
        source = retain_igdb_media(data, igdb_rom)
        retain_provider_media_inventory(data, "igdb", source)
    if rom.sgdb_id:
        from handler.metadata import meta_sgdb_handler

        sgdb_rom = await meta_sgdb_handler.get_rom_by_id(rom.sgdb_id)
        sgdb_source = sgdb_rom.get("provider_media")
        if sgdb_rom.get("sgdb_id") and isinstance(sgdb_source, dict):
            retain_provider_media_inventory(
                data, "sgdb", cast(dict[str, object], sgdb_source)
            )
    if data["igdb_metadata"] == rom.igdb_metadata:
        return rom, inventories
    updated = db_rom_handler.update_rom(
        rom.id,
        {"igdb_metadata": data["igdb_metadata"]},
        expected_updated_at=expected_version,
    )
    if updated is None:
        raise ProviderMediaOperationError("publication", "Media catalog changed")
    return updated, retained_provider_media_inventories(updated)


async def refresh_provider_media_inventories(
    rom,
    expected_version,
    inventories: dict[str, dict[str, object]],
    *,
    selection_seed: bytes | None = None,
    chooser: Callable[[tuple[str, str, RomOwnedMediaRole]], bytes] | None = None,
):
    """Reconcile every retained actual-origin inventory without source ordering."""
    failures: list[ProviderMediaFailure] = []
    candidates_by_provider: dict[str, list[ProviderMediaCandidate]] = {}
    candidates_by_role: dict[RomOwnedMediaRole, list[ProviderMediaCandidate]] = {}
    for provider, source in inventories.items():
        try:
            candidates, normalization_failures = discover_provider_media(
                provider, source
            )
        except ValueError:
            failures.extend(
                _normalization_failure(provider, role)
                for role in {
                    RomOwnedMediaRole.COVER,
                    RomOwnedMediaRole.SCREENSHOT,
                    RomOwnedMediaRole.ARTWORK,
                    RomOwnedMediaRole.LOGO,
                }
            )
            continue
        candidates_by_provider[provider] = candidates
        failures.extend(normalization_failures)
        for candidate in candidates:
            candidates_by_role.setdefault(candidate.role, []).append(candidate)

    active_by_role = (
        db_provider_media_inventory_handler.get_active_provider_media_by_role(rom.id)
    )
    all_candidates = [
        candidate
        for candidates in candidates_by_provider.values()
        for candidate in candidates
    ]
    suppressed = db_rom_handler.get_provider_media_suppressions(rom.id, all_candidates)
    seed = selection_seed if selection_seed is not None else token_bytes(32)
    approved_by_provider: dict[str, set[tuple[str, str, RomOwnedMediaRole]]] = {}
    for role, candidates in candidates_by_role.items():
        active = active_by_role.get(role, {})
        admitted = admit_provider_media_candidates(
            rom.id,
            role,
            (candidate_key(candidate) for candidate in candidates),
            active,
            seed,
            chooser,
        )
        reusable = set(active).intersection(
            candidate_key(candidate) for candidate in candidates
        )
        for key in admitted | reusable:
            if key not in suppressed:
                approved_by_provider.setdefault(key[0], set()).add(key)

    for provider, candidates in candidates_by_provider.items():
        approved = approved_by_provider.get(provider, set())
        if not approved:
            continue
        rom, provider_failures = await refresh_provider_owned_media(
            rom,
            expected_version,
            provider,
            candidates=[
                candidate
                for candidate in candidates
                if candidate_key(candidate) in approved
            ],
        )
        expected_version = rom.updated_at
        failures.extend(provider_failures)
    return rom, failures


async def refresh_provider_owned_media(
    rom,
    expected_version,
    provider: str,
    source: dict[str, object] | None = None,
    *,
    candidates: list[ProviderMediaCandidate] | None = None,
):
    """Refresh persisted provider images within their publication transaction."""
    if not isinstance(provider, str) or not provider:
        raise ValueError("Provider is required")
    source = source if source is not None else persisted_provider_media(rom, provider)
    failures: list[ProviderMediaFailure] = []
    try:
        if candidates is None:
            candidate_list, normalization_failures = discover_provider_media(
                provider, source
            )
            apply_role_admission = True
        else:
            candidate_list, normalization_failures = candidates, []
            apply_role_admission = False
    except ValueError as exc:
        raise ProviderMediaOperationError(
            "normalization", "Provider media catalog is invalid"
        ) from exc
    failures.extend(normalization_failures)
    suppressed = db_rom_handler.get_provider_media_suppressions(rom.id, candidate_list)
    active_by_role = (
        db_provider_media_inventory_handler.get_active_provider_media_by_role(rom.id)
    )
    if apply_role_admission:
        seed = token_bytes(32)
        approved = admit_provider_media_by_role(
            rom.id,
            (
                (candidate.role, candidate_key(candidate))
                for candidate in candidate_list
            ),
            active_by_role,
            seed,
        )
        candidate_list = [
            candidate
            for candidate in candidate_list
            if candidate_key(candidate) in approved
        ]
    for candidate in candidate_list:
        if candidate_key(candidate) in suppressed:
            continue
        if candidate_key(candidate) in active_by_role.get(candidate.role, {}):
            continue
        path = None
        unit = None
        try:
            scope = (
                ScanMediaBatch(rom.id, rom.platform_id, fs_resource_handler.storage)
                if current_scan_write_context() is not None
                else nullcontext()
            )
            with scope as unit:
                try:
                    path, mime_type = await _download_provider_image(rom, candidate)
                except ProviderMediaOperationError:
                    raise
                except (ValueError, OSError) as exc:
                    # Once the downloader returns a path, later failures are publication.
                    raise ProviderMediaOperationError("download", str(exc)) from exc

                def reconcile(
                    session,
                    rom=rom,
                    expected_version=expected_version,
                    candidate=candidate,
                    mime_type=mime_type,
                    path=path,
                ):
                    kwargs = {"session": session} if session is not None else {}
                    locked_active = db_provider_media_inventory_handler.get_active_provider_media_by_role(
                        rom.id, **kwargs
                    ).get(
                        candidate.role, {}
                    )
                    if candidate_key(candidate) in locked_active:
                        raise ProviderMediaOperationError(
                            "publication", "Provider media was already published"
                        )
                    if len(locked_active) >= _MAX_PROVIDER_MEDIA_PER_ROLE:
                        raise ProviderMediaOperationError(
                            "publication", "Provider media role capacity reached"
                        )
                    applied = db_rom_handler.reconcile_provider_owned_media(
                        rom.id,
                        expected_version,
                        candidate.provider,
                        candidate.provider_media_id,
                        candidate.role,
                        candidate.display_label,
                        mime_type,
                        path,
                        **kwargs,
                    )
                    if applied is None:
                        raise ProviderMediaOperationError(
                            "publication", "Media catalog changed"
                        )
                    return applied

                applied = (
                    unit.publish_and_associate(reconcile) if unit else reconcile(None)
                )
                expected_version = applied.rom.updated_at
                rom = applied.rom
        except (ValueError, OSError) as exc:
            if path is not None and unit is None:
                await fs_resource_handler.remove_file(path)
            failures.append(
                ProviderMediaFailure(
                    candidate.provider_media_id,
                    candidate.role,
                    (
                        exc.stage
                        if isinstance(exc, ProviderMediaOperationError)
                        else "publication" if path is not None else "storage"
                    ),
                    str(exc),
                )
            )
    return rom, failures
