"""Explicit provider-media discovery for the parent owned-media catalog.

This module deliberately consumes persisted provider media only.  It never
starts a scan and it never grants filesystem authority.
"""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import PurePosixPath
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from handler.metadata.igdb_contracts import IGDBRom
from models.rom import Rom, RomOwnedMediaRole, derive_owned_media_display_label

_PROVIDER_MEDIA_KEYS = (
    "url_covers",
    "url_screenshots",
    "url_artworks",
    "url_logos",
    "url_heroes",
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


@dataclass(frozen=True, slots=True)
class ProviderMediaOutcome:
    """URL-free publication result, owned by the media publisher."""

    role: RomOwnedMediaRole
    provider: str
    outcome: str
    count: int = 1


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
        ("url_heroes", RomOwnedMediaRole.HERO),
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


def without_provider_media_inventory(
    metadata: dict[str, object] | None, provider: str
) -> dict[str, object]:
    """Remove one origin snapshot without touching other provider inventories."""
    cleaned = dict(metadata or {})
    raw = cleaned.get(_PROVIDER_INVENTORIES_KEY)
    inventories = dict(raw) if isinstance(raw, dict) else {}
    inventories.pop(provider, None)
    cleaned[_PROVIDER_INVENTORIES_KEY] = inventories
    return cleaned


from handler.metadata.provider_media_refresh import (  # noqa: E402
    prepare_provider_media_refresh,
    provider_media_outcome_counts,
    refresh_provider_media_inventories,
    refresh_provider_owned_media,
)

__all__ = (
    "prepare_provider_media_refresh",
    "provider_media_outcome_counts",
    "refresh_provider_media_inventories",
    "refresh_provider_owned_media",
)
