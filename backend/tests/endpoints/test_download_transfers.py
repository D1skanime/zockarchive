from datetime import UTC, datetime, timedelta

import pytest
from fastapi import status
from tests.conftest import session

from endpoints.download_manifest_serialization import serialize_download_manifest
from endpoints.download_transfers import _conflict
from handler.database import db_download_manifest_handler
from models.download_manifest import (
    DownloadManifest,
    DownloadManifestComponent,
    DownloadManifestMember,
    DownloadManifestOrder,
    DownloadManifestPlanEntry,
    DownloadManifestPlanEntryKind,
)
from models.download_source_version import (
    DownloadSourceVersion,
    DownloadSourceVersionStatus,
)
from models.permission import HiddenEntity, PermEntity
from models.rom import RomComponent, RomComponentKind, RomComponentManifestMember


@pytest.fixture
def manifest(rom, admin_user):
    component = RomComponent(
        rom_id=rom.id, relative_path="base", kind=RomComponentKind.BASE
    )
    source = RomComponentManifestMember(
        component=component,
        relative_path="base/game.iso",
        size_bytes=42,
        sha256="a" * 64,
    )
    companion_source = RomComponentManifestMember(
        component=component,
        relative_path="base/readme.nfo",
        size_bytes=17,
        sha256="b" * 64,
    )
    with session.begin() as db:
        db.add(component)
        db.flush()
        saved = DownloadManifest(
            user_id=admin_user.id,
            rom_id=rom.id,
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        selected = DownloadManifestComponent(manifest=saved, component=component)
        member = DownloadManifestMember(
            component=selected,
            manifest_member=source,
            destination="game.iso",
            size_bytes=42,
            sha256="a" * 64,
            snapshot='"snapshot"',
            mtime_ns=1,
        )
        companion_member = DownloadManifestMember(
            component=selected,
            manifest_member=companion_source,
            destination="readme.nfo",
            size_bytes=17,
            sha256="b" * 64,
            snapshot='"companion-snapshot"',
            mtime_ns=2,
        )
        db.add(saved)
        db.flush()
        version = DownloadSourceVersion(
            manifest_member_id=source.id,
            source_binding="b" * 64,
            size_bytes=42,
            source_sha256="a" * 64,
            content_sha256="a" * 64,
            block_size_bytes=42,
            status=DownloadSourceVersionStatus.READY,
            prepared_bytes=42,
        )
        db.add(version)
        db.flush()
        member.source_version_id = version.id
        companion_version = DownloadSourceVersion(
            manifest_member_id=companion_source.id,
            source_binding="c" * 64,
            size_bytes=17,
            source_sha256="b" * 64,
            content_sha256="b" * 64,
            block_size_bytes=17,
            status=DownloadSourceVersionStatus.READY,
            prepared_bytes=17,
        )
        db.add(companion_version)
        db.flush()
        companion_member.source_version_id = companion_version.id
        order = DownloadManifestOrder(manifest=saved, revision="test")
        order.entries.append(
            DownloadManifestPlanEntry(
                member=member,
                source_version_id=version.id,
                ordinal=0,
                kind=DownloadManifestPlanEntryKind.ORIGINAL_COMPANION,
                destination="game.iso",
                byte_offset=0,
                byte_length=42,
                evidence_sha256="a" * 64,
            )
        )
        order.entries.append(
            DownloadManifestPlanEntry(
                member=companion_member,
                source_version_id=companion_version.id,
                ordinal=1,
                kind=DownloadManifestPlanEntryKind.ORIGINAL_COMPANION,
                destination="readme.nfo",
                byte_offset=0,
                byte_length=17,
                evidence_sha256="b" * 64,
            )
        )
        db.add(order)
        db.flush()
        return saved


def _headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


class _UnchangedManifestFilesystem:
    def light_revalidate_download_manifest_member(self, *_args):
        return "UNCHANGED_BY_LIGHT_CHECK"


@pytest.fixture(autouse=True)
def _manifest_filesystem(monkeypatch):
    monkeypatch.setattr(
        db_download_manifest_handler,
        "_filesystem_handler",
        _UnchangedManifestFilesystem(),
    )


def test_transfer_history_requires_authentication(client, manifest):
    response = client.get(f"/api/download-transfer-sessions/{manifest.id}")
    assert response.status_code in (
        status.HTTP_401_UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND,
    )


def test_order_endpoints_serialize_new_and_existing_orders_after_session_close(
    client, access_token, manifest
):
    headers = _headers(access_token)
    payload = {"manifest_id": manifest.id, "mode": "standard"}
    manifest_response = serialize_download_manifest(manifest)
    assert manifest_response.transfer_plan is not None
    plan_entries = manifest_response.transfer_plan.entries
    assert len(plan_entries) == 2
    assert {entry.download for entry in plan_entries} == {
        f"/api/download-manifests/{manifest.id}/files/{entry.member_id}"
        for entry in plan_entries
    }

    created = client.post(
        "/api/download-transfer-sessions/orders", headers=headers, json=payload
    )

    assert created.status_code == status.HTTP_200_OK
    created_body = created.json()
    assert created_body["manifest_id"] == manifest.id
    assert {entry["plan_entry_id"] for entry in created_body["entries"]} == {
        entry.entry_id for entry in plan_entries
    }
    assert {entry.entry_id: entry.member_id for entry in plan_entries} == {
        entry["plan_entry_id"]: plan_entry.member_id
        for entry, plan_entry in zip(created_body["entries"], plan_entries, strict=True)
    }
    assert all(entry["attempts"] == [] for entry in created_body["entries"])

    existing = client.post(
        "/api/download-transfer-sessions/orders", headers=headers, json=payload
    )

    assert existing.status_code == status.HTTP_200_OK
    assert existing.json()["id"] == created_body["id"]
    existing_entries = existing.json()["entries"]
    assert {entry["plan_entry_id"] for entry in existing_entries} == {
        entry.entry_id for entry in plan_entries
    }
    entry = existing_entries[0]

    claimed = client.post(
        f"/api/download-transfer-sessions/orders/{created_body['id']}/entries/{entry['id']}/claim",
        headers=headers,
    )
    assert claimed.status_code == status.HTTP_200_OK

    observed = client.post(
        f"/api/download-transfer-sessions/orders/{created_body['id']}/entries/{entry['id']}/attempts/{claimed.json()['id']}/observe",
        headers=headers,
        json={"observed_bytes": entry["expected_bytes"]},
    )
    assert observed.status_code == status.HTTP_200_OK
    assert observed.json()["observed_bytes"] == entry["expected_bytes"]

    completed = client.post(
        f"/api/download-transfer-sessions/orders/{created_body['id']}/entries/{entry['id']}/attempts/{claimed.json()['id']}/finish",
        headers=headers,
        json={"outcome": "completed", "durable": True},
    )

    assert completed.status_code == status.HTTP_200_OK
    assert completed.json()["entries"][0]["attempts"][0]["status"] == "completed"

    missing_entry = client.post(
        f"/api/download-transfer-sessions/orders/{created_body['id']}/entries/00000000-0000-4000-8000-000000000000/claim",
        headers=headers,
    )
    assert missing_entry.status_code == status.HTTP_409_CONFLICT
    assert missing_entry.json()["detail"]["code"] == "invalid_transition"

    listed = client.get("/api/download-transfer-sessions/orders", headers=headers)
    assert listed.status_code == status.HTTP_200_OK
    assert listed.json()[0]["id"] == created_body["id"]


def test_clearing_order_history_keeps_active_claims_and_hides_inactive_orders(
    client, access_token, manifest, rom
):
    """The overview can hide history, but never terminates an active handoff."""
    headers = _headers(access_token)
    created = client.post(
        "/api/download-transfer-sessions/orders",
        headers=headers,
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_200_OK
    order = created.json()
    entry = order["entries"][0]

    claimed = client.post(
        f"/api/download-transfer-sessions/orders/{order['id']}/entries/{entry['id']}/claim",
        headers=headers,
    )
    assert claimed.status_code == status.HTTP_200_OK

    while_active = client.delete(
        f"/api/download-transfer-sessions/orders?rom_id={rom.id}", headers=headers
    )
    assert while_active.status_code == status.HTTP_204_NO_CONTENT
    still_visible = client.get(
        "/api/download-transfer-sessions/orders", headers=headers
    )
    assert [item["id"] for item in still_visible.json()] == [order["id"]]

    finished = client.post(
        f"/api/download-transfer-sessions/orders/{order['id']}/entries/{entry['id']}/attempts/{claimed.json()['id']}/finish",
        headers=headers,
        json={"outcome": "failed", "error_code": "native_browser_outcome_unknown"},
    )
    assert finished.status_code == status.HTTP_200_OK

    dismissed = client.delete(
        f"/api/download-transfer-sessions/orders?rom_id={rom.id}", headers=headers
    )
    assert dismissed.status_code == status.HTTP_204_NO_CONTENT
    after_reload = client.get("/api/download-transfer-sessions/orders", headers=headers)
    assert after_reload.status_code == status.HTTP_200_OK
    assert after_reload.json() == []

    recreated = client.post(
        "/api/download-transfer-sessions/orders",
        headers=headers,
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert recreated.status_code == status.HTTP_200_OK
    assert recreated.json()["id"] != order["id"]


def test_native_handoff_entry_can_be_hidden_and_restored_for_a_reused_order(
    client, access_token, manifest
):
    """A history-only native handoff must not leave a partial order unstartable."""
    headers = _headers(access_token)
    created = client.post(
        "/api/download-transfer-sessions/orders",
        headers=headers,
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_200_OK
    order = created.json()
    native_entry, queued_entry = order["entries"]

    claimed = client.post(
        f"/api/download-transfer-sessions/orders/{order['id']}/entries/{native_entry['id']}/claim",
        headers=headers,
    )
    assert claimed.status_code == status.HTTP_200_OK
    finished = client.post(
        f"/api/download-transfer-sessions/orders/{order['id']}/entries/{native_entry['id']}/attempts/{claimed.json()['id']}/finish",
        headers=headers,
        json={"outcome": "failed", "error_code": "native_browser_outcome_unknown"},
    )
    assert finished.status_code == status.HTTP_200_OK

    dismissed = client.delete(
        f"/api/download-transfer-sessions/orders/{order['id']}/entries/{native_entry['id']}",
        headers=headers,
    )
    assert dismissed.status_code == status.HTTP_204_NO_CONTENT
    hidden = client.get("/api/download-transfer-sessions/orders", headers=headers)
    assert hidden.status_code == status.HTTP_200_OK
    assert [entry["id"] for entry in hidden.json()[0]["entries"]] == [
        queued_entry["id"]
    ]

    reused = client.post(
        "/api/download-transfer-sessions/orders",
        headers=headers,
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert reused.status_code == status.HTTP_200_OK
    assert reused.json()["id"] == order["id"]
    assert {entry["id"] for entry in reused.json()["entries"]} == {
        native_entry["id"],
        queued_entry["id"],
    }

    reclaimed = client.post(
        f"/api/download-transfer-sessions/orders/{order['id']}/entries/{native_entry['id']}/claim",
        headers=headers,
    )
    assert reclaimed.status_code == status.HTTP_200_OK


def test_individual_history_removal_rejects_queued_active_and_regular_failed_entries(
    client, access_token, manifest
):
    """Only a known native handoff may use the non-terminal history exception."""
    headers = _headers(access_token)
    created = client.post(
        "/api/download-transfer-sessions/orders",
        headers=headers,
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_200_OK
    order = created.json()
    entry = order["entries"][0]
    entry_url = (
        f"/api/download-transfer-sessions/orders/{order['id']}/entries/{entry['id']}"
    )

    queued = client.delete(entry_url, headers=headers)
    assert queued.status_code == status.HTTP_409_CONFLICT

    claimed = client.post(f"{entry_url}/claim", headers=headers)
    assert claimed.status_code == status.HTTP_200_OK
    active = client.delete(entry_url, headers=headers)
    assert active.status_code == status.HTTP_409_CONFLICT

    failed = client.post(
        f"{entry_url}/attempts/{claimed.json()['id']}/finish",
        headers=headers,
        json={"outcome": "failed", "error_code": "network_unavailable"},
    )
    assert failed.status_code == status.HTTP_200_OK
    ordinary_failure = client.delete(entry_url, headers=headers)
    assert ordinary_failure.status_code == status.HTTP_409_CONFLICT


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ("local digest does not match manifest", "integrity_mismatch"),
        ("observed bytes must be monotonic", "invalid_observation"),
        ("session is closed or unavailable", "session_closed"),
        ("pause requires an active item", "invalid_transition"),
    ],
)
def test_transfer_conflicts_are_machine_readable(message, code):
    response = _conflict(ValueError(message))

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.detail["code"] == code


def test_transfer_history_masks_foreign_owner(
    client, access_token, viewer_access_token, manifest
):
    created = client.post(
        "/api/download-transfer-sessions",
        headers=_headers(access_token),
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_201_CREATED

    response = client.get(
        f"/api/download-transfer-sessions/{created.json()['id']}",
        headers=_headers(viewer_access_token),
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json() == {"detail": "Download transfer session not found"}


def test_transfer_history_list_excludes_currently_hidden_rom(
    client, viewer_access_token, viewer_user, manifest, rom
):
    with session.begin() as db:
        saved_manifest = db.get(DownloadManifest, manifest.id)
        assert saved_manifest is not None
        saved_manifest.user_id = viewer_user.id

    headers = _headers(viewer_access_token)
    created = client.post(
        "/api/download-transfer-sessions",
        headers=headers,
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_201_CREATED

    with session.begin() as db:
        db.add(
            HiddenEntity(
                entity=PermEntity.ROMS,
                entity_id=rom.id,
                user_id=viewer_user.id,
            )
        )

    response = client.get("/api/download-transfer-sessions", headers=headers)
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


def test_transfer_payload_rejects_unknown_fields(client, access_token, manifest):
    response = client.post(
        "/api/download-transfer-sessions",
        headers=_headers(access_token),
        json={
            "manifest_id": manifest.id,
            "mode": "standard",
            "path": "/tmp/x",
            "zip": True,
            "desktop": True,
        },
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


def test_standard_transfer_response_does_not_claim_local_storage(
    client, access_token, manifest
):
    created = client.post(
        "/api/download-transfer-sessions",
        headers=_headers(access_token),
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_201_CREATED
    body = created.json()
    assert body["mode"] == "standard"
    assert all(item["status"] == "queued" for item in body["items"])
    assert all(
        forbidden not in created.text
        for forbidden in ("source_path", "fs_path", "file://", "token", "credential")
    )


def test_cancelling_an_active_transfer_returns_the_cancelled_session(
    client, access_token, manifest
):
    headers = _headers(access_token)
    created = client.post(
        "/api/download-transfer-sessions",
        headers=headers,
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_201_CREATED

    cancelled = client.post(
        f"/api/download-transfer-sessions/{created.json()['id']}/cancel",
        headers=headers,
    )

    assert cancelled.status_code == status.HTTP_200_OK
    assert cancelled.json()["status"] == "cancelled"


def test_transfer_history_supports_owner_scoped_rom_and_manifest_filters(
    client, access_token, manifest, rom
):
    created = client.post(
        "/api/download-transfer-sessions",
        headers=_headers(access_token),
        json={"manifest_id": manifest.id, "mode": "standard"},
    )
    assert created.status_code == status.HTTP_201_CREATED

    headers = _headers(access_token)
    unfiltered = client.get("/api/download-transfer-sessions", headers=headers)
    by_rom = client.get(
        f"/api/download-transfer-sessions?rom_id={rom.id}", headers=headers
    )
    by_manifest = client.get(
        f"/api/download-transfer-sessions?manifest_id={manifest.id}", headers=headers
    )
    unmatched = client.get(
        "/api/download-transfer-sessions?rom_id=999999", headers=headers
    )

    assert unfiltered.status_code == status.HTTP_200_OK
    assert by_rom.status_code == status.HTTP_200_OK
    assert by_manifest.status_code == status.HTTP_200_OK
    assert unmatched.status_code == status.HTTP_200_OK
    assert len(unfiltered.json()) == len(by_rom.json()) == len(by_manifest.json()) == 1
    assert unmatched.json() == []


@pytest.mark.parametrize(
    "query",
    ["rom_id=0", "manifest_id=not-a-uuid"],
)
def test_transfer_history_filters_are_validated(client, access_token, query):
    response = client.get(
        f"/api/download-transfer-sessions?{query}",
        headers=_headers(access_token),
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
