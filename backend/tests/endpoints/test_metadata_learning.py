"""Direct endpoint contracts for learned-link visibility and revocation."""

import inspect
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException, status

from endpoints import metadata_learning
from handler.metadata.learning.links import ActiveLearningLink, ActiveLearningLinksPage
from handler.metadata.learning.repository import learning_link_reason


def _link(link_id: int, source_rom_id: int) -> ActiveLearningLink:
    return ActiveLearningLink(
        id=link_id,
        event_id=link_id + 100,
        platform_id=4,
        source_rom_id=source_rom_id,
        source_context=f"source {link_id}",
        provider="launchbox",
        provider_id=str(link_id + 9000),
        explanation="aus deiner bestätigten Korrektur gelernt",
    )


def _raw(function):
    return inspect.unwrap(function)


def test_list_links_excludes_hidden_source_roms_after_bounded_query(monkeypatch):
    visible, hidden = _link(1, 41), _link(2, 42)
    repository = Mock(
        active_links=Mock(
            return_value=ActiveLearningLinksPage([visible, hidden], total=1)
        )
    )
    permissions = SimpleNamespace(
        hidden_platform_ids=frozenset(),
        hidden_rom_ids=frozenset({hidden.source_rom_id}),
        is_admin=False,
        can_see_rom=lambda rom_id, _platform_id: rom_id == visible.source_rom_id,
    )
    monkeypatch.setattr(
        metadata_learning, "MetadataLearningRepository", lambda: repository
    )
    monkeypatch.setattr(
        metadata_learning, "get_permissions", lambda _request: permissions
    )

    response = _raw(metadata_learning.list_links)(SimpleNamespace(), limit=50, offset=0)

    assert [link.id for link in response.items] == [visible.id]
    assert (response.total, response.limit, response.offset) == (1, 50, 0)
    repository.active_links.assert_called_once_with(
        limit=50,
        offset=0,
        hidden_platform_ids=permissions.hidden_platform_ids,
        hidden_rom_ids=permissions.hidden_rom_ids,
        is_admin=False,
    )


def test_list_links_normalizes_known_legacy_reason_without_mutating_evidence(
    monkeypatch,
):
    link = _link(5, 45)
    repository = Mock(
        active_links=Mock(return_value=ActiveLearningLinksPage([link], total=1))
    )
    permissions = SimpleNamespace(
        hidden_platform_ids=frozenset(),
        hidden_rom_ids=frozenset(),
        is_admin=True,
        can_see_rom=lambda *_args: True,
    )
    monkeypatch.setattr(
        metadata_learning, "MetadataLearningRepository", lambda: repository
    )
    monkeypatch.setattr(
        metadata_learning, "get_permissions", lambda _request: permissions
    )

    response = _raw(metadata_learning.list_links)(SimpleNamespace(), limit=50, offset=0)

    assert response.items[0].reason == "learned_from_correction"
    assert link.explanation == "aus deiner bestätigten Korrektur gelernt"


def test_learning_link_reason_preserves_unknown_stored_value():
    value = "operator supplied explanation"

    assert learning_link_reason(value) == value


def test_revoke_link_denies_hidden_source_without_rebuilding(monkeypatch):
    link = _link(3, 43)
    repository = Mock(active_link=Mock(return_value=link))
    permissions = SimpleNamespace(can_see_rom=lambda *_args: False)
    request = SimpleNamespace(user=SimpleNamespace(id=17))
    monkeypatch.setattr(
        metadata_learning, "MetadataLearningRepository", lambda: repository
    )
    monkeypatch.setattr(
        metadata_learning, "get_permissions", lambda _request: permissions
    )

    with pytest.raises(HTTPException) as raised:
        _raw(metadata_learning.revoke_link)(request, link.id)

    assert raised.value.status_code == status.HTTP_404_NOT_FOUND
    repository.retract_link.assert_not_called()


def test_revoke_link_rebuilds_visible_source_with_operator_identity(monkeypatch):
    link = _link(4, 44)
    repository = Mock(active_link=Mock(return_value=link))
    permissions = SimpleNamespace(can_see_rom=lambda *_args: True)
    request = SimpleNamespace(user=SimpleNamespace(id=18))
    monkeypatch.setattr(
        metadata_learning, "MetadataLearningRepository", lambda: repository
    )
    monkeypatch.setattr(
        metadata_learning, "get_permissions", lambda _request: permissions
    )

    _raw(metadata_learning.revoke_link)(request, link.id)

    repository.retract_link.assert_called_once_with(
        idempotency_key=f"operator-retract:{link.event_id}:18",
        event_id=link.event_id,
        actor_id=18,
    )
