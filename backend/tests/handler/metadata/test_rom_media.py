import sys
from datetime import datetime, timezone
from hashlib import sha256
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from handler.metadata import rom_media

provider_media_refresh = sys.modules["handler.metadata.provider_media_refresh"]


def _rom():
    return SimpleNamespace(
        id=73,
        updated_at=datetime(2026, 9, 30, tzinfo=timezone.utc),
        platform_id=1,
        igdb_id=None,
        sgdb_id=None,
        igdb_metadata=None,
        url_cover="https://cdn.example/cover.webp",
        url_screenshots=["https://cdn.example/shot.webp"],
    )


@pytest.mark.asyncio
async def test_refresh_uses_explicit_provider_and_keeps_sibling_after_download_failure(
    monkeypatch,
):
    rom = _rom()
    download = AsyncMock(
        side_effect=[
            ValueError("cover unavailable"),
            ("roms/73/shot.webp", "image/webp"),
        ]
    )
    reconcile = MagicMock(
        side_effect=lambda *args: SimpleNamespace(
            rom=SimpleNamespace(id=73, updated_at=args[1]),
        )
    )
    monkeypatch.setattr(provider_media_refresh, "_download_provider_image", download)
    monkeypatch.setattr(
        provider_media_refresh.db_rom_handler,
        "reconcile_provider_owned_media",
        reconcile,
    )
    monkeypatch.setattr(
        provider_media_refresh.fs_resource_handler, "remove_file", AsyncMock()
    )

    refreshed, failures = await provider_media_refresh.refresh_provider_owned_media(
        rom, rom.updated_at, "steam"
    )

    assert refreshed.id == 73
    assert len(failures) == 1
    assert download.await_count == 2
    assert all(call.args[1].provider == "steam" for call in download.await_args_list)
    assert reconcile.call_count == 1
    assert reconcile.call_args.args[2] == "steam"


@pytest.mark.asyncio
async def test_refresh_does_not_swallow_programming_errors(monkeypatch):
    rom = _rom()
    monkeypatch.setattr(
        provider_media_refresh,
        "_download_provider_image",
        AsyncMock(side_effect=RuntimeError("bug")),
    )

    with pytest.raises(RuntimeError, match="bug"):
        await provider_media_refresh.refresh_provider_owned_media(
            rom, rom.updated_at, "steam"
        )


def test_discovery_does_not_read_rom_metadata_source():
    assert rom_media.discover_provider_media(
        "selected-provider",
        {"url_screenshots": [], "url_artworks": []},
    ) == ([], [])


def test_legacy_url_only_artwork_keeps_stable_suppression_identity():
    legacy_url = "https://images.example/artwork.webp?width=1280&height=720"

    candidates, failures = rom_media.discover_provider_media(
        "igdb", {"url_artworks": [legacy_url]}
    )

    assert failures == []
    assert len(candidates) == 1
    assert candidates[0].role is rom_media.RomOwnedMediaRole.ARTWORK
    normalized_url = "https://images.example/artwork.webp?height=720&width=1280"
    assert candidates[0].url == normalized_url
    assert (
        candidates[0].provider_media_id
        == f"url-sha256:{sha256(normalized_url.encode()).hexdigest()}"
    )


def test_discovery_keeps_valid_artwork_and_logos_when_cover_inventory_is_large():
    candidates, failures = rom_media.discover_provider_media(
        "sgdb",
        {
            "url_covers": [
                f"https://images.example/covers/{index}.png" for index in range(810)
            ],
            "url_artworks": ["https://images.example/artwork.png"],
            "url_logos": ["https://images.example/logo.png"],
        },
    )

    assert failures == []
    assert (
        sum(
            candidate.role is rom_media.RomOwnedMediaRole.COVER
            for candidate in candidates
        )
        == 810
    )
    assert {
        candidate.role
        for candidate in candidates
        if candidate.url.endswith(("artwork.png", "logo.png"))
    } == {rom_media.RomOwnedMediaRole.ARTWORK, rom_media.RomOwnedMediaRole.LOGO}


@pytest.mark.asyncio
async def test_prepare_refresh_replaces_same_igdb_snapshot_with_current_catalog(
    monkeypatch,
):
    rom = _rom()
    rom.igdb_id = 73
    rom.igdb_metadata = {
        "provider_media": {"url_screenshots": ["https://images.example/old.webp"]}
    }
    current_catalog = {
        "igdb_id": 73,
        "url_cover": "https://images.example/cover.webp",
        "url_screenshots": ["https://images.example/new.webp"],
        "url_artworks": [],
    }
    lookup = AsyncMock(return_value=current_catalog)
    provider_source = {
        "url_covers": ["https://images.example/cover.webp"],
        "url_screenshots": ["https://images.example/new.webp"],
        "url_artworks": [],
    }
    source = provider_source
    updated = SimpleNamespace(
        id=73,
        updated_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
        igdb_metadata={
            "provider_media": source,
            "provider_media_inventories": {"igdb": source},
        },
    )
    update = MagicMock(return_value=updated)
    monkeypatch.setattr("handler.metadata.meta_igdb_handler.get_rom_by_id", lookup)
    monkeypatch.setattr(provider_media_refresh.db_rom_handler, "update_rom", update)

    refreshed, inventories = (
        await provider_media_refresh.prepare_provider_media_refresh(rom, rom.updated_at)
    )

    assert refreshed is updated
    assert inventories == {"igdb": source}
    lookup.assert_awaited_once_with(rom, 73)
    update.assert_called_once_with(
        73,
        {
            "igdb_metadata": {
                "provider_media": provider_source,
                "provider_media_inventories": {"igdb": source},
            }
        },
        expected_updated_at=rom.updated_at,
    )
    assert rom.igdb_metadata["provider_media"]["url_screenshots"] == [
        "https://images.example/old.webp"
    ]


@pytest.mark.asyncio
async def test_prepare_refresh_preserves_snapshot_when_current_igdb_lookup_fails(
    monkeypatch,
):
    rom = _rom()
    rom.igdb_id = 73
    rom.igdb_metadata = {
        "provider_media": {"url_screenshots": ["https://images.example/old.webp"]}
    }
    lookup = AsyncMock(side_effect=httpx.RequestError("offline"))
    update = MagicMock()
    monkeypatch.setattr("handler.metadata.meta_igdb_handler.get_rom_by_id", lookup)
    monkeypatch.setattr(provider_media_refresh.db_rom_handler, "update_rom", update)

    with pytest.raises(rom_media.ProviderMediaOperationError, match="catalog") as exc:
        await provider_media_refresh.prepare_provider_media_refresh(rom, rom.updated_at)

    assert exc.value.stage == "lookup"
    update.assert_not_called()
    assert rom.igdb_metadata == {
        "provider_media": {"url_screenshots": ["https://images.example/old.webp"]}
    }


@pytest.mark.asyncio
async def test_refresh_reuses_active_media_and_retries_failed_missing_candidate(
    monkeypatch,
):
    rom = _rom()
    source: dict[str, object] = {
        "url_covers": [{"id": "cover-1", "url": "https://images.example/cover.webp"}],
        "url_screenshots": [
            {"id": "shot-1", "url": "https://images.example/shot.webp"}
        ],
    }
    reusable = SimpleNamespace(
        role=rom_media.RomOwnedMediaRole.COVER,
        owned_path="roms/73/cover.webp",
    )
    monkeypatch.setattr(
        provider_media_refresh.db_rom_handler,
        "get_provider_media_suppressions",
        MagicMock(return_value=set()),
    )
    inventory = MagicMock(
        return_value={
            rom_media.RomOwnedMediaRole.COVER: {
                ("igdb", "cover-1", rom_media.RomOwnedMediaRole.COVER): reusable
            }
        }
    )
    monkeypatch.setattr(
        provider_media_refresh.db_provider_media_inventory_handler,
        "get_active_provider_media_by_role",
        inventory,
    )
    download = AsyncMock(
        side_effect=[ValueError("temporary"), ("roms/73/shot.webp", "image/webp")]
    )
    reconcile = MagicMock(
        side_effect=lambda *args, **kwargs: SimpleNamespace(
            rom=SimpleNamespace(id=73, updated_at=rom.updated_at)
        )
    )
    monkeypatch.setattr(provider_media_refresh, "_download_provider_image", download)
    monkeypatch.setattr(
        provider_media_refresh.db_rom_handler,
        "reconcile_provider_owned_media",
        reconcile,
    )
    monkeypatch.setattr(
        provider_media_refresh.fs_resource_handler, "remove_file", AsyncMock()
    )

    _, failures = await provider_media_refresh.refresh_provider_owned_media(
        rom, rom.updated_at, "igdb", source
    )
    _, retry_failures = await provider_media_refresh.refresh_provider_owned_media(
        rom, rom.updated_at, "igdb", source
    )

    assert [failure.provider_media_id for failure in failures] == ["shot-1"]
    assert failures[0].stage == "download"
    assert retry_failures == []
    assert [call.args[1].provider_media_id for call in download.await_args_list] == [
        "shot-1",
        "shot-1",
    ]
    # Admission re-reads the inventory before each candidate and again while
    # publishing, so a retry observes the fresh retained-media state.
    assert inventory.call_count == 7
    assert reconcile.call_count == 1
    assert reconcile.call_args.args[3] == "shot-1"


@pytest.mark.asyncio
async def test_inventory_refresh_balances_providers_and_only_counts_published_additions(
    monkeypatch,
):
    rom = _rom()
    active: dict[rom_media.RomOwnedMediaRole, dict[tuple, object]] = {
        rom_media.RomOwnedMediaRole.COVER: {
            ("igdb", "retained", rom_media.RomOwnedMediaRole.COVER): object()
        }
    }
    inventories = {
        "igdb": {"url_covers": [{"id": "igdb-1", "url": "https://e.test/a.webp"}]},
        "sgdb": {"url_covers": [{"id": "sgdb-1", "url": "https://e.test/b.webp"}]},
    }
    monkeypatch.setattr(
        provider_media_refresh.db_provider_media_inventory_handler,
        "get_active_provider_media_by_role",
        MagicMock(
            side_effect=lambda _rom_id: {
                role: dict(items) for role, items in active.items()
            }
        ),
    )
    monkeypatch.setattr(
        provider_media_refresh.db_rom_handler,
        "get_provider_media_suppressions",
        MagicMock(return_value=set()),
    )
    published: list[str] = []

    async def publish(current, version, provider, *, candidates):
        candidate = candidates[0]
        key = (candidate.provider, candidate.provider_media_id, candidate.role)
        active.setdefault(candidate.role, {})[key] = object()
        published.append(provider)
        return current, []

    monkeypatch.setattr(provider_media_refresh, "refresh_provider_owned_media", publish)

    _, failures, outcomes = (
        await provider_media_refresh.refresh_provider_media_inventories(
            rom,
            rom.updated_at,
            inventories,
            selection_seed=b"fixed-seed",
            chooser=lambda key: key[0].encode(),
        )
    )

    assert failures == []
    assert published == ["igdb", "sgdb"]
    assert [(item.provider, item.outcome) for item in outcomes] == [
        ("igdb", "added"),
        ("sgdb", "added"),
    ]


@pytest.mark.asyncio
async def test_inventory_refresh_reports_reuse_and_suppression_without_false_additions(
    monkeypatch,
):
    rom = _rom()
    role = rom_media.RomOwnedMediaRole.HERO
    reusable = ("sgdb", "existing", role)
    suppressed = ("sgdb", "hidden", role)
    active = {role: {reusable: object()}}
    inventories = {
        "sgdb": {
            "url_heroes": [
                {"id": "existing", "url": "https://e.test/existing.webp"},
                {"id": "hidden", "url": "https://e.test/hidden.webp"},
            ]
        }
    }
    monkeypatch.setattr(
        provider_media_refresh.db_provider_media_inventory_handler,
        "get_active_provider_media_by_role",
        MagicMock(return_value=active),
    )
    monkeypatch.setattr(
        provider_media_refresh.db_rom_handler,
        "get_provider_media_suppressions",
        MagicMock(return_value={suppressed}),
    )
    publish = AsyncMock()
    monkeypatch.setattr(provider_media_refresh, "refresh_provider_owned_media", publish)

    _, failures, outcomes = (
        await provider_media_refresh.refresh_provider_media_inventories(
            rom, rom.updated_at, inventories, selection_seed=b"fixed-seed"
        )
    )

    assert failures == []
    publish.assert_not_awaited()
    assert [(item.provider, item.outcome) for item in outcomes] == [
        ("sgdb", "present"),
        ("sgdb", "suppressed"),
    ]
