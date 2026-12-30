from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from endpoints import metadata_catalog
from endpoints.responses.metadata_catalog import (
    CatalogDraftCreate,
    CatalogLinkDecision,
    CatalogPackageImport,
)
from handler.auth.constants import Scope
from models.metadata_catalog import (
    CatalogGenerationState,
    CatalogLinkState,
    CatalogTrustLevel,
)
from models.user import Role


def _generation() -> SimpleNamespace:
    return SimpleNamespace(
        id=14,
        release_id=9,
        state=CatalogGenerationState.ACTIVE,
        entry_count=2,
        manifest_digest="a" * 64,
    )


def _request() -> Request:
    return cast(Request, SimpleNamespace(user=SimpleNamespace(id=7)))


def _curation_request(username: str) -> Request:
    return cast(
        Request,
        SimpleNamespace(
            user=SimpleNamespace(id=7, username=username, role=Role.ADMIN),
            auth=SimpleNamespace(scopes=[Scope.USERS_READ, Scope.USERS_WRITE]),
        ),
    )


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
    schedule = Mock()
    monkeypatch.setattr(
        metadata_catalog, "_schedule_editorial_indexes_after_switch", schedule
    )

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
    activate.assert_called_once_with(14, actor_id=7)
    rollback.assert_called_once_with(14, actor_id=7)
    assert schedule.call_count == 2
    assert [call.args[1] for call in schedule.call_args_list] == [
        "za.fixture",
        "za.fixture",
    ]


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


def test_official_package_request_queues_the_typed_signature_payload(
    monkeypatch,
) -> None:
    payload = CatalogPackageImport(
        manifest='{"schema_version":"2"}',
        shards={"entries-00001.jsonl": "{}\n"},
        source_label="Publisher package",
        trust_level="official",
        signature="detached-signature",
    )
    create_import_job = Mock(return_value="import-id")
    enqueue = Mock(return_value=SimpleNamespace(id="rq-id"))
    monkeypatch.setattr(metadata_catalog, "create_import_job", create_import_job)
    monkeypatch.setattr(metadata_catalog.low_prio_queue, "enqueue", enqueue)

    response = metadata_catalog.stage_catalog_package.__wrapped__(_request(), payload)

    assert response.model_dump() == {
        "job_id": "rq-id",
        "state": "queued",
        "generation_id": None,
        "error": None,
    }
    create_import_job.assert_called_once_with(payload.model_dump())
    enqueue.assert_called_once_with(
        metadata_catalog.import_metadata_catalog_task.run,
        kwargs={"import_id": "import-id"},
        job_timeout=metadata_catalog.import_metadata_catalog_task.timeout,
        meta={
            "task_name": metadata_catalog.import_metadata_catalog_task.title,
            "state": "queued",
        },
    )


def test_curation_owner_boundary_preserves_owner_access_and_rejects_other_admin(
    monkeypatch,
) -> None:
    handler = metadata_catalog.db_metadata_catalog_handler
    create_draft = Mock(return_value=SimpleNamespace(id=9))
    monkeypatch.setattr(metadata_catalog, "METADATA_CATALOG_CURATION_ENABLED", True)
    monkeypatch.setattr(
        metadata_catalog, "METADATA_CATALOG_CURATION_OWNER_USERNAME", "publisher-owner"
    )
    monkeypatch.setattr(handler, "create_draft", create_draft)
    monkeypatch.setattr(metadata_catalog, "_draft_response", lambda draft: draft)
    payload = CatalogDraftCreate(
        namespace="za.publisher", rom_id=1, source_label="Reviewed field"
    )

    owner_status = metadata_catalog.get_curation_status.__wrapped__(
        _curation_request("publisher-owner")
    )
    other_status = metadata_catalog.get_curation_status.__wrapped__(
        _curation_request("another-admin")
    )
    assert owner_status.model_dump() == {
        "enabled": True,
        "can_curate": True,
        "owner_restricted": True,
        "can_publish": True,
    }
    assert other_status.model_dump()["can_curate"] is False
    assert other_status.model_dump()["can_publish"] is False

    with pytest.raises(HTTPException, match="curation is restricted") as error:
        metadata_catalog.create_catalog_draft.__wrapped__(
            _curation_request("another-admin"), payload
        )
    assert error.value.status_code == 403
    create_draft.assert_not_called()

    assert (
        metadata_catalog.create_catalog_draft.__wrapped__(
            _curation_request("publisher-owner"), payload
        ).id
        == 9
    )
    create_draft.assert_called_once_with(**payload.model_dump())


def test_disabled_curation_rejects_draft_before_handler_mutation(monkeypatch) -> None:
    create_draft = Mock()
    monkeypatch.setattr(metadata_catalog, "METADATA_CATALOG_CURATION_ENABLED", False)
    monkeypatch.setattr(
        metadata_catalog.db_metadata_catalog_handler, "create_draft", create_draft
    )

    with pytest.raises(HTTPException, match="curation is disabled") as error:
        metadata_catalog.create_catalog_draft.__wrapped__(
            _curation_request("publisher-owner"),
            CatalogDraftCreate(
                namespace="za.publisher", rom_id=1, source_label="Reviewed field"
            ),
        )

    assert error.value.status_code == 404
    create_draft.assert_not_called()
