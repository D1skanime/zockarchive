from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from endpoints import search
from handler.database import db_rom_handler
from handler.metadata.learning.candidates import LearningCandidate
from handler.metadata.learning.features import extract_features
from handler.metadata.learning.links import ActiveLearningLink
from handler.metadata.learning.ranker import LocalLearningRanker


@pytest.mark.parametrize("locale", ["de-DE", "fr-FR", "en"])
@pytest.mark.parametrize("mode", ["name", "id"])
def test_ss_search_captures_locale_and_preview(
    client, access_token, rom, monkeypatch, locale, mode
):
    for name in (
        "igdb",
        "moby",
        "flashpoint",
        "launchbox",
        "steam",
        "sgdb",
        "libretro",
    ):
        handler = getattr(search, "meta_" + name + "_handler")
        for method in (
            "get_matched_rom_by_id",
            "get_matched_roms_by_name",
            "get_rom_by_id",
        ):
            if hasattr(handler, method):
                monkeypatch.setattr(
                    type(handler),
                    method,
                    AsyncMock(return_value=None if mode == "id" else []),
                )
    monkeypatch.setattr(
        type(search.meta_sgdb_handler),
        "get_details_by_names",
        AsyncMock(return_value={"sgdb_id": None}),
    )
    monkeypatch.setattr(
        type(search.meta_libretro_handler),
        "get_rom",
        AsyncMock(return_value={"libretro_id": None}),
    )
    monkeypatch.setattr(type(search.meta_ss_handler), "is_enabled", lambda self: True)
    ss = {
        "ss_id": 33333,
        "name": "Localized game",
        "ss_metadata": {
            "text_variants": {
                locale[:2]: {
                    "source_language": locale[:2],
                    "summary": "Localized preview",
                }
            }
        },
    }
    call = AsyncMock(return_value=ss if mode == "id" else [ss])
    monkeypatch.setattr(
        type(search.meta_ss_handler),
        "get_matched_rom_by_id" if mode == "id" else "get_matched_roms_by_name",
        call,
    )
    response = client.get(
        "/api/search/roms",
        headers={"Authorization": f"Bearer {access_token}"},
        params={
            "rom_id": rom.id,
            "search_term": "33333" if mode == "id" else "Game",
            "search_by": mode,
            "metadata_locale": locale,
        },
    )
    assert response.status_code == 200, response.text
    assert call.await_args is not None
    assert call.await_args.kwargs["metadata_locale"] == locale[:2]
    assert (
        response.json()[0]["ss_metadata"]["text_variants"][locale[:2]]["summary"]
        == "Localized preview"
    )
    assert db_rom_handler.get_rom(rom.id).ss_id == rom.ss_id


def test_steam_id_search_returns_localized_provider_preview(
    client, access_token, rom, monkeypatch
):
    for name in ("igdb", "moby", "ss", "launchbox"):
        handler = getattr(search, "meta_" + name + "_handler")
        monkeypatch.setattr(
            type(handler), "get_matched_rom_by_id", AsyncMock(return_value=None)
        )
    monkeypatch.setattr(
        type(search.meta_steam_handler), "is_enabled", lambda self: True
    )
    result = {
        "steam_id": 700,
        "name": "Steam identity",
        "steam_metadata": {
            "app_id": 700,
            "source": "storefront",
            "text_variants": {
                "fr": {
                    "source_language": "french",
                    "requested_language": "french",
                    "language_evidence": "provider_slot",
                    "summary": "Texte français",
                },
                "en": {"source_language": "english", "summary": "English preview"},
            },
        },
    }
    fetch = AsyncMock(return_value=result)
    monkeypatch.setattr(type(search.meta_steam_handler), "get_rom_by_id", fetch)
    monkeypatch.setattr(
        type(search.meta_sgdb_handler),
        "get_details_by_names",
        AsyncMock(return_value={"sgdb_id": None}),
    )
    monkeypatch.setattr(
        type(search.meta_libretro_handler),
        "get_rom",
        AsyncMock(return_value={"libretro_id": None}),
    )
    response = client.get(
        "/api/search/roms",
        headers={"Authorization": f"Bearer {access_token}"},
        params={
            "rom_id": rom.id,
            "search_by": "id",
            "search_term": "700",
            "metadata_locale": "fr-FR",
        },
    )
    assert response.status_code == 200, response.text
    assert len(response.json()) == 1
    assert response.json()[0]["steam_id"] == 700
    assert (
        response.json()[0]["steam_metadata"]["text_variants"]["fr"]["source_language"]
        == "french"
    )
    assert fetch.await_args is not None
    assert fetch.await_args.kwargs["metadata_locale"] == "fr"


def test_search_uses_original_context_for_exact_learning_reuse(
    client, access_token, rom, monkeypatch
):
    rom.fs_name = "Arcadia Quest II (USA) [NES].zip"
    rom.fs_name_no_tags = "Arcadia Quest II"
    rom = db_rom_handler.update_rom(
        rom.id,
        {"fs_name": "Arcadia Quest II (USA) [NES].zip"},
    )
    assert rom is not None
    launchbox_search = AsyncMock(
        return_value=[{"launchbox_id": 9101, "name": "Arcadia Quest II"}]
    )
    for name in ("igdb", "moby", "ss", "flashpoint", "steam", "sgdb"):
        handler = getattr(search, f"meta_{name}_handler")
        monkeypatch.setattr(
            type(handler), "get_matched_roms_by_name", AsyncMock(return_value=[])
        )
    monkeypatch.setattr(
        type(search.meta_launchbox_handler),
        "get_matched_roms_by_name",
        launchbox_search,
    )
    monkeypatch.setattr(
        type(search.meta_launchbox_handler), "is_cloud_enabled", lambda _self: True
    )
    monkeypatch.setattr(
        type(search.meta_libretro_handler),
        "get_rom",
        AsyncMock(return_value={"libretro_id": None}),
    )
    exact = ActiveLearningLink(
        id=1,
        event_id=2,
        platform_id=rom.platform_id,
        source_rom_id=rom.id,
        source_context="arcadia quest ii usa nes zip",
        provider="launchbox",
        provider_id="9101",
        explanation="aus deiner bestätigten Korrektur gelernt",
    )
    learning = SimpleNamespace(
        ensure_current_state=Mock(),
        model_state=lambda: None,
        exact_link=Mock(return_value=exact),
        candidates=Mock(return_value=()),
    )
    monkeypatch.setattr(
        "handler.metadata.learning.MetadataLearningRepository", lambda: learning
    )

    response = client.get(
        "/api/search/roms",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"rom_id": rom.id, "search_term": "edited provider query"},
    )

    assert response.status_code == 200, response.text
    assert response.json()[0]["learning_level"] == "exact"
    launchbox_search.assert_awaited_once_with(
        "edited provider query", rom.platform.slug
    )
    learning.exact_link.assert_called_once_with(
        platform_id=rom.platform_id,
        source_context="Arcadia Quest II (USA) [NES].zip",
    )
    learning.candidates.assert_called_once_with(
        platform_id=rom.platform_id,
        source_context="Arcadia Quest II (USA) [NES].zip",
        limit=24,
    )


def test_search_keeps_dominated_similar_candidate_open_after_learning(
    client, access_token, rom, monkeypatch
):
    rom = db_rom_handler.update_rom(
        rom.id,
        {"fs_name": "Arcadia Quest.rom"},
    )
    assert rom is not None
    for name in ("igdb", "moby", "ss", "flashpoint", "steam", "sgdb"):
        handler = getattr(search, f"meta_{name}_handler")
        monkeypatch.setattr(
            type(handler), "get_matched_roms_by_name", AsyncMock(return_value=[])
        )
    monkeypatch.setattr(
        type(search.meta_launchbox_handler),
        "get_matched_roms_by_name",
        AsyncMock(
            return_value=[
                {"launchbox_id": 9102, "name": "Arcadia Quest"},
                {"launchbox_id": 9106, "name": "Arcadia Quest II"},
            ]
        ),
    )
    monkeypatch.setattr(
        type(search.meta_launchbox_handler), "is_cloud_enabled", lambda _self: True
    )
    monkeypatch.setattr(
        type(search.meta_libretro_handler),
        "get_rom",
        AsyncMock(return_value={"libretro_id": None}),
    )
    learning = SimpleNamespace(
        ensure_current_state=Mock(),
        model_state=Mock(
            return_value=SimpleNamespace(
                coefficients=LocalLearningRanker().weights,
                trained_at=object(),
                active_event_count=2,
            )
        ),
        exact_link=Mock(return_value=None),
        candidates=Mock(
            return_value=tuple(
                LearningCandidate(
                    event_id=index,
                    platform_id=rom.platform_id,
                    source_context=source_context,
                    provider="launchbox",
                    provider_id="9102",
                    selected_title="Arcadia Quest",
                    selected_features=extract_features(source_context, "Arcadia Quest"),
                )
                for index, source_context in enumerate(
                    ("Arcadia Quest (USA).zip", "Arcadia Quest retail-disc.zip"),
                    start=1,
                )
            )
        ),
    )
    monkeypatch.setattr(
        "handler.metadata.learning.MetadataLearningRepository", lambda: learning
    )

    response = client.get(
        "/api/search/roms",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"rom_id": rom.id, "search_term": "edited provider query"},
    )

    assert response.status_code == 200, response.text
    results = {result["launchbox_id"]: result for result in response.json()}
    assert results[9102]["learning_level"] == "suggestion"
    assert results[9102]["learning_reasons"] == [
        "independent_confirmed_contexts",
        "positive_evidence_profile",
    ]
    assert results[9106]["learning_level"] == "open"
    assert results[9106]["learning_reasons"] == ["no_confirmed_examples"]
