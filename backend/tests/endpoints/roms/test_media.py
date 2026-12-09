"""Contracts for parent-owned media discovery, storage, and mutation responses."""

from unittest.mock import AsyncMock

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from handler.database import db_rom_handler
from handler.metadata.rom_media import (
    ProviderMediaFailure,
    ProviderMediaOperationError,
    ProviderMediaOutcome,
    discover_provider_media,
)
from models.rom import (
    Rom,
    RomFile,
    RomFileCategory,
    RomOwnedMediaRole,
    RomOwnedMediaSurface,
)


def test_provider_discovery_normalizes_https_url_and_uses_digest_identity() -> None:
    candidates, failures = discover_provider_media(
        "igdb",
        {"url_screenshots": ["https://images.igdb.com/a.png?b=2&a=1#fragment"]},
    )

    assert failures == []
    assert len(candidates) == 1
    assert candidates[0].url == "https://images.igdb.com/a.png?a=1&b=2"
    assert candidates[0].provider_media_id == (
        "url-sha256:631703e43d3d497a541d2759ae5e2e7e4452558ef853995586db11e59798ac92"
    )


def test_provider_discovery_reports_non_https_urls_without_discarding_other_roles() -> (
    None
):
    candidates, failures = discover_provider_media(
        "igdb",
        {
            "url_covers": ["https://images.igdb.com/cover.png"],
            "url_screenshots": ["http://invalid/image.png"],
            "url_artworks": ["https://images.igdb.com/artwork.png"],
            "url_logos": ["https://images.igdb.com/logo.png"],
        },
    )

    assert [(candidate.role, candidate.url) for candidate in candidates] == [
        (RomOwnedMediaRole.COVER, "https://images.igdb.com/cover.png"),
        (RomOwnedMediaRole.ARTWORK, "https://images.igdb.com/artwork.png"),
        (RomOwnedMediaRole.LOGO, "https://images.igdb.com/logo.png"),
    ]
    assert failures == [
        ProviderMediaFailure(
            "igdb",
            RomOwnedMediaRole.SCREENSHOT,
            "normalization",
            "Invalid provider media",
        )
    ]


def test_setting_media_placement_returns_a_hydrated_detailed_rom(
    client: TestClient, access_token: str, rom: Rom
) -> None:
    media = db_rom_handler.create_owned_upload_media(
        rom.id,
        rom.updated_at,
        RomOwnedMediaRole.ARTWORK,
        "test-artwork.webp",
        "image/webp",
        "roms/1/media/upload/test-artwork.webp",
    )
    assert media is not None

    response = client.post(
        f"/api/roms/{rom.id}/media/placements",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "media_id": media.media.id,
            "expected_version": media.rom.updated_at.isoformat(),
            "surface": RomOwnedMediaSurface.OVERVIEW.value,
        },
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["id"] == rom.id


def test_replace_local_background_audio_requires_same_rom_soundtrack(
    client: TestClient, access_token: str, rom: Rom
) -> None:
    soundtrack = db_rom_handler.add_rom_file(
        RomFile(
            rom_id=rom.id,
            file_name="track.mp3",
            file_path=f"{rom.fs_path}/OST",
            category=RomFileCategory.SOUNDTRACK,
            last_modified=1700000000.0,
        )
    )

    response = client.put(
        f"/api/roms/{rom.id}/media/local-background-audio",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "file_ids": [soundtrack.id],
            "expected_version": rom.updated_at.isoformat(),
        },
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["local_background_audio_file_ids"] == [soundtrack.id]


def test_replace_owned_background_audio_returns_hydrated_selection(
    client: TestClient, access_token: str, rom: Rom
) -> None:
    track = db_rom_handler.create_owned_upload_media(
        rom.id,
        rom.updated_at,
        RomOwnedMediaRole.SOUNDTRACK,
        "track.mp3",
        "audio/mpeg",
        "roms/1/media/upload/track.mp3",
    )
    assert track is not None

    response = client.put(
        f"/api/roms/{rom.id}/media/owned-background-audio",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "media_ids": [track.media.id],
            "expected_version": track.rom.updated_at.isoformat(),
        },
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["owned_background_audio_media_ids"] == [track.media.id]


def test_logo_selection_is_atomic_clearable_and_version_guarded(
    client: TestClient, access_token: str, rom: Rom
) -> None:
    logo = db_rom_handler.create_owned_upload_media(
        rom.id,
        rom.updated_at,
        RomOwnedMediaRole.LOGO,
        "title-logo.png",
        "image/png",
        "roms/1/media/upload/title-logo.png",
    )
    assert logo is not None
    headers = {"Authorization": f"Bearer {access_token}"}

    selected = client.put(
        f"/api/roms/{rom.id}/media/logo",
        headers=headers,
        json={
            "media_id": logo.media.id,
            "expected_version": logo.rom.updated_at.isoformat(),
        },
    )

    assert selected.status_code == status.HTTP_200_OK
    assert selected.json()["active_owned_logo_media_id"] == logo.media.id
    selected_version = selected.json()["updated_at"]

    stale = client.put(
        f"/api/roms/{rom.id}/media/logo",
        headers=headers,
        json={
            "media_id": None,
            "expected_version": logo.rom.updated_at.isoformat(),
        },
    )
    assert stale.status_code == status.HTTP_409_CONFLICT

    cleared = client.put(
        f"/api/roms/{rom.id}/media/logo",
        headers=headers,
        json={"media_id": None, "expected_version": selected_version},
    )
    assert cleared.status_code == status.HTTP_200_OK
    assert cleared.json()["active_owned_logo_media_id"] is None


def test_hero_selection_is_atomic_clearable_and_rejects_non_hero_targets(
    client: TestClient, access_token: str, rom: Rom
) -> None:
    hero = db_rom_handler.create_owned_upload_media(
        rom.id,
        rom.updated_at,
        RomOwnedMediaRole.HERO,
        "hero.webp",
        "image/webp",
        "roms/1/media/upload/hero.webp",
    )
    assert hero is not None
    logo = db_rom_handler.create_owned_upload_media(
        rom.id,
        hero.rom.updated_at,
        RomOwnedMediaRole.LOGO,
        "logo.webp",
        "image/webp",
        "roms/1/media/upload/logo.webp",
    )
    assert logo is not None
    headers = {"Authorization": f"Bearer {access_token}"}

    selected = client.put(
        f"/api/roms/{rom.id}/media/hero",
        headers=headers,
        json={
            "media_id": hero.media.id,
            "expected_version": logo.rom.updated_at.isoformat(),
        },
    )
    assert selected.status_code == status.HTTP_200_OK
    assert selected.json()["active_owned_hero_media_id"] == hero.media.id

    stale = client.put(
        f"/api/roms/{rom.id}/media/hero",
        headers=headers,
        json={"media_id": None, "expected_version": logo.rom.updated_at.isoformat()},
    )
    assert stale.status_code == status.HTTP_409_CONFLICT

    non_hero = client.put(
        f"/api/roms/{rom.id}/media/hero",
        headers=headers,
        json={
            "media_id": logo.media.id,
            "expected_version": selected.json()["updated_at"],
        },
    )
    assert non_hero.status_code == status.HTTP_409_CONFLICT

    cleared = client.put(
        f"/api/roms/{rom.id}/media/hero",
        headers=headers,
        json={"media_id": None, "expected_version": selected.json()["updated_at"]},
    )
    assert cleared.status_code == status.HTTP_200_OK
    assert cleared.json()["active_owned_hero_media_id"] is None


def test_hero_focus_persists_a_complete_pair_and_can_be_reset(
    client: TestClient, access_token: str, rom: Rom
) -> None:
    hero = db_rom_handler.create_owned_upload_media(
        rom.id,
        rom.updated_at,
        RomOwnedMediaRole.HERO,
        "hero.webp",
        "image/webp",
        "roms/1/media/upload/hero.webp",
    )
    assert hero is not None
    headers = {"Authorization": f"Bearer {access_token}"}

    focused = client.put(
        f"/api/roms/{rom.id}/media/hero/focus",
        headers=headers,
        json={
            "media_id": hero.media.id,
            "focus_x": 10,
            "focus_y": 35,
            "expected_version": hero.rom.updated_at.isoformat(),
        },
    )

    assert focused.status_code == status.HTTP_200_OK
    focused_media = next(
        item for item in focused.json()["owned_media"] if item["id"] == hero.media.id
    )
    assert focused_media["focus_x"] == 10
    assert focused_media["focus_y"] == 35

    reset = client.put(
        f"/api/roms/{rom.id}/media/hero/focus",
        headers=headers,
        json={
            "media_id": hero.media.id,
            "focus_x": None,
            "focus_y": None,
            "expected_version": focused.json()["updated_at"],
        },
    )

    assert reset.status_code == status.HTTP_200_OK
    reset_media = next(
        item for item in reset.json()["owned_media"] if item["id"] == hero.media.id
    )
    assert reset_media["focus_x"] is None
    assert reset_media["focus_y"] is None


def test_hero_focus_rejects_invalid_pairs_and_stale_or_non_hero_targets(
    client: TestClient, access_token: str, rom: Rom
) -> None:
    hero = db_rom_handler.create_owned_upload_media(
        rom.id,
        rom.updated_at,
        RomOwnedMediaRole.HERO,
        "hero.webp",
        "image/webp",
        "roms/1/media/upload/hero.webp",
    )
    assert hero is not None
    logo = db_rom_handler.create_owned_upload_media(
        rom.id,
        hero.rom.updated_at,
        RomOwnedMediaRole.LOGO,
        "logo.webp",
        "image/webp",
        "roms/1/media/upload/logo.webp",
    )
    assert logo is not None
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"/api/roms/{rom.id}/media/hero/focus"

    incomplete = client.put(
        url,
        headers=headers,
        json={
            "media_id": hero.media.id,
            "focus_x": 10,
            "focus_y": None,
            "expected_version": logo.rom.updated_at.isoformat(),
        },
    )
    out_of_range = client.put(
        url,
        headers=headers,
        json={
            "media_id": hero.media.id,
            "focus_x": 101,
            "focus_y": 35,
            "expected_version": logo.rom.updated_at.isoformat(),
        },
    )
    stale = client.put(
        url,
        headers=headers,
        json={
            "media_id": hero.media.id,
            "focus_x": 10,
            "focus_y": 35,
            "expected_version": hero.rom.updated_at.isoformat(),
        },
    )
    non_hero = client.put(
        url,
        headers=headers,
        json={
            "media_id": logo.media.id,
            "focus_x": 10,
            "focus_y": 35,
            "expected_version": logo.rom.updated_at.isoformat(),
        },
    )

    assert incomplete.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert out_of_range.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert stale.status_code == status.HTTP_409_CONFLICT
    assert non_hero.status_code == status.HTTP_409_CONFLICT


def test_visual_upload_returns_structured_limit_and_validation_errors(
    client: TestClient, access_token: str, rom: Rom, monkeypatch
) -> None:
    monkeypatch.setattr("endpoints.roms.media._IMAGE_LIMIT", 10)
    headers = {"Authorization": f"Bearer {access_token}"}
    too_large = client.post(
        f"/api/roms/{rom.id}/media/upload",
        headers=headers,
        data={"role": "hero", "expected_version": rom.updated_at.isoformat()},
        files={"media": ("hero.webp", b"x" * 11, "image/webp")},
    )
    assert too_large.status_code == status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
    assert too_large.json()["detail"] == {
        "code": "media_too_large",
        "message": "Owned media image exceeds the 10 MiB limit",
        "limit_bytes": 10,
    }

    invalid = client.post(
        f"/api/roms/{rom.id}/media/upload",
        headers=headers,
        data={"role": "hero", "expected_version": rom.updated_at.isoformat()},
        files={"media": ("hero.webp", b"bad", "image/webp")},
    )
    assert invalid.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert invalid.json()["detail"]["code"] == "invalid_visual_media"


async def test_provider_delete_removes_owned_file_and_keeps_tombstone(
    client: TestClient, access_token: str, rom: Rom, monkeypatch
) -> None:
    media = db_rom_handler.reconcile_provider_owned_media(
        rom.id,
        rom.updated_at,
        "provider",
        "cover-1",
        RomOwnedMediaRole.ARTWORK,
        "cover.webp",
        "image/webp",
        "roms/1/media/provider/cover.webp",
    )
    assert media is not None

    remove_file = AsyncMock()
    monkeypatch.setattr(
        "endpoints.roms.media.fs_resource_handler.remove_file",
        remove_file,
    )

    response = client.delete(
        f"/api/roms/{rom.id}/media/{media.media.id}",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"expected_version": media.rom.updated_at.isoformat()},
    )

    assert response.status_code == status.HTTP_200_OK
    remove_file.assert_awaited_once_with("roms/1/media/provider/cover.webp")

    persisted = db_rom_handler.get_rom(rom.id)
    assert persisted is not None
    tombstone = next(
        item for item in persisted.owned_media if item.id == media.media.id
    )
    assert tombstone.operator_suppressed is True
    assert tombstone.owned_path is None


def test_viewer_cannot_delete_provider_artwork(
    client: TestClient, viewer_access_token: str, rom: Rom
) -> None:
    media = db_rom_handler.reconcile_provider_owned_media(
        rom.id,
        rom.updated_at,
        "provider",
        "artwork-1",
        RomOwnedMediaRole.ARTWORK,
        "artwork.webp",
        "image/webp",
        "roms/1/media/provider/artwork.webp",
    )
    assert media is not None

    response = client.delete(
        f"/api/roms/{rom.id}/media/{media.media.id}",
        headers={"Authorization": f"Bearer {viewer_access_token}"},
        params={"expected_version": media.rom.updated_at.isoformat()},
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_explicit_refresh_preserves_suppression_policy(
    client, access_token, rom, monkeypatch
):
    refresh = AsyncMock(return_value=(rom, [], []))
    monkeypatch.setattr(
        "endpoints.roms.media.refresh_provider_media_inventories", refresh
    )
    response = client.post(
        f"/api/roms/{rom.id}/media/refresh",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"expected_version": rom.updated_at.isoformat()},
    )
    assert response.status_code == 200
    assert "restore_suppressed" not in refresh.call_args.kwargs


def test_explicit_refresh_hands_prepared_catalog_to_owned_media_reconciliation(
    client: TestClient, access_token: str, rom: Rom, monkeypatch
) -> None:
    prepared = db_rom_handler.update_rom(rom.id, {"igdb_id": 73})
    assert prepared is not None
    source = {"url_screenshots": ["https://images.example/current.webp"]}
    inventories = {"igdb": source}
    prepare = AsyncMock(return_value=(prepared, inventories))
    refresh = AsyncMock(return_value=(prepared, [], []))
    monkeypatch.setattr("endpoints.roms.media.prepare_provider_media_refresh", prepare)
    monkeypatch.setattr(
        "endpoints.roms.media.refresh_provider_media_inventories", refresh
    )

    response = client.post(
        f"/api/roms/{rom.id}/media/refresh",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"expected_version": rom.updated_at.isoformat()},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["rom"]["id"] == rom.id
    assert prepare.await_count == 1
    prepare_call = prepare.await_args
    assert prepare_call is not None
    prepared_rom, requested_version = prepare_call.args
    assert prepared_rom.id == rom.id
    assert requested_version.isoformat() == rom.updated_at.isoformat()
    refresh.assert_awaited_once_with(prepared, prepared.updated_at, inventories)


@pytest.mark.parametrize(
    ("error", "detail"),
    [
        (ProviderMediaOperationError("lookup", "provider unavailable"), "lookup"),
        (ValueError("invalid provider media"), "normalization"),
    ],
)
def test_explicit_refresh_returns_retryable_conflicts_for_prepare_failures(
    client: TestClient, access_token: str, rom: Rom, monkeypatch, error, detail: str
) -> None:
    monkeypatch.setattr(
        "endpoints.roms.media.prepare_provider_media_refresh",
        AsyncMock(side_effect=error),
    )

    response = client.post(
        f"/api/roms/{rom.id}/media/refresh",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"expected_version": rom.updated_at.isoformat()},
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json()["detail"] == f"Provider media {detail} failed"


def test_explicit_refresh_identifies_the_partial_candidate_in_its_conflict(
    client: TestClient, access_token: str, rom: Rom, monkeypatch
) -> None:
    source = {"url_screenshots": ["https://images.example/current.webp"]}
    prepare = AsyncMock(return_value=(rom, {"igdb": source}))
    refresh = AsyncMock(
        return_value=(
            rom,
            [
                ProviderMediaFailure(
                    "screenshot-7",
                    RomOwnedMediaRole.SCREENSHOT,
                    "download",
                    "timeout",
                )
            ],
            [
                ProviderMediaOutcome(
                    RomOwnedMediaRole.SCREENSHOT,
                    "igdb",
                    "provider_failure",
                )
            ],
        )
    )
    monkeypatch.setattr("endpoints.roms.media.prepare_provider_media_refresh", prepare)
    monkeypatch.setattr(
        "endpoints.roms.media.refresh_provider_media_inventories", refresh
    )

    response = client.post(
        f"/api/roms/{rom.id}/media/refresh",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"expected_version": rom.updated_at.isoformat()},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["provider_media_outcomes"] == [
        {
            "role": "screenshot",
            "provider": "igdb",
            "outcome": "provider_failure",
            "count": 1,
        }
    ]


def test_delete_original_cover_is_versioned_and_preserves_uploads(
    client, access_token, rom
):
    current = db_rom_handler.update_rom(
        rom.id,
        {
            "path_cover_l": "roms/1/cover/big.png",
            "original_cover_path_l": "roms/1/cover/big.png",
            "original_cover_url": "https://example.org/cover.png",
        },
    )
    headers = {"Authorization": f"Bearer {access_token}"}
    response = client.delete(
        f"/api/roms/{rom.id}/media/cover/original",
        headers=headers,
        params={"expected_version": current.updated_at.isoformat()},
    )
    assert response.status_code == 200
    assert response.json()["original_cover_path_large"] is None
    stale = client.delete(
        f"/api/roms/{rom.id}/media/cover/original",
        headers=headers,
        params={"expected_version": current.updated_at.isoformat()},
    )
    assert stale.status_code == 409


def test_delete_original_cover_requires_authentication(client, rom):
    response = client.delete(
        f"/api/roms/{rom.id}/media/cover/original",
        params={"expected_version": rom.updated_at.isoformat()},
    )
    assert response.status_code == 401


def test_viewer_cannot_delete_original_cover(client, viewer_access_token, rom):
    current = db_rom_handler.update_rom(
        rom.id,
        {
            "original_cover_path_l": "roms/1/cover/big.png",
        },
    )
    response = client.delete(
        f"/api/roms/{rom.id}/media/cover/original",
        headers={"Authorization": f"Bearer {viewer_access_token}"},
        params={"expected_version": current.updated_at.isoformat()},
    )
    assert response.status_code == 403
    assert (
        db_rom_handler.get_rom(rom.id).original_cover_path_l == "roms/1/cover/big.png"
    )
