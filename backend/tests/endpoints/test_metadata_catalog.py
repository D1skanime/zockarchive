from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from endpoints import metadata_catalog
from endpoints.responses.metadata_catalog import CatalogLinkDecision
from models.metadata_catalog import (
    CatalogGenerationState,
    CatalogLinkState,
    CatalogTrustLevel,
)


def _generation() -> SimpleNamespace:
    return SimpleNamespace(
        id=14,
        release_id=9,
        state=CatalogGenerationState.ACTIVE,
        entry_count=2,
        manifest_digest="a" * 64,
    )


def _request() -> Request:
    return cast(Request, object())


def test_activate_and_rollback_keep_operator_trust_visible(monkeypatch) -> None:
    generation = _generation()
    release = SimpleNamespace(
        namespace="za.fixture",
        trust_level=CatalogTrustLevel.LOCAL,
        source_label="Local operator package",
    )
    handler = metadata_catalog.db_metadata_catalog_handler
    activate = Mock(return_value=generation)
    rollback = Mock(return_value=generation)
    monkeypatch.setattr(handler, "activate", activate)
    monkeypatch.setattr(handler, "rollback", rollback)
    monkeypatch.setattr(handler, "get_release", Mock(return_value=release))

    activated = metadata_catalog.activate_catalog_generation.__wrapped__(
        _request(), generation.id
    )
    rolled_back = metadata_catalog.rollback_catalog_generation.__wrapped__(
        _request(), generation.id
    )

    assert activated.model_dump() == {
        "id": 14,
        "state": "active",
        "entry_count": 2,
        "manifest_digest": "a" * 64,
        "namespace": "za.fixture",
        "trust_level": "local",
        "source_label": "Local operator package",
    }
    assert rolled_back == activated
    activate.assert_called_once_with(14)
    rollback.assert_called_once_with(14)


@pytest.mark.parametrize("operation", ["activate", "rollback"])
def test_generation_switch_reports_an_unusable_generation_without_mutating_links(
    monkeypatch, operation: str
) -> None:
    handler = metadata_catalog.db_metadata_catalog_handler
    monkeypatch.setattr(
        handler, operation, Mock(side_effect=ValueError("not verified"))
    )
    endpoint = getattr(metadata_catalog, f"{operation}_catalog_generation").__wrapped__

    with pytest.raises(HTTPException) as error:
        endpoint(_request(), 14)

    assert error.value.status_code == 409
    assert error.value.detail == "not verified"


def test_component_link_rejection_sends_only_the_component_target(monkeypatch) -> None:
    handler = metadata_catalog.db_metadata_catalog_handler
    decide = Mock()
    monkeypatch.setattr(handler, "decide_local_link", decide)
    payload = CatalogLinkDecision(
        namespace="za.fixture",
        catalog_id="22222222-2222-4222-8222-222222222222",
        component_id=20,
        state="rejected",
    )

    metadata_catalog.decide_catalog_link.__wrapped__(_request(), payload)

    decide.assert_called_once_with(
        namespace="za.fixture",
        catalog_id="22222222-2222-4222-8222-222222222222",
        rom_id=None,
        component_id=20,
        state=CatalogLinkState.REJECTED,
    )
