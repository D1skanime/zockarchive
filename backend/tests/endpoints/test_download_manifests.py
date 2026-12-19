from datetime import UTC, datetime, timedelta
from typing import Any, cast

import pytest
from fastapi import Response, status
from sqlalchemy import select
from tests.conftest import session

from endpoints import download_manifests as download_manifests_endpoint
from exceptions.storage_read import MappedReadError
from handler.database import db_download_manifest_handler, db_rom_handler
from handler.database.download_source_evidence_preparation import (
    prepare_source_evidence,
)
from handler.download_manifest_delivery import lease_manifest_chunks
from handler.download_manifest_evidence_contract import (
    DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
)
from handler.filesystem.download_manifest_transfer import (
    DownloadManifestBlockEvidence,
    DownloadManifestTransferResult,
    DownloadManifestTransferState,
    VerifiedDownloadManifestTransferLease,
)
from handler.filesystem.roms_handler import DownloadManifestMemberEvidence
from models.download_archive_set import DownloadArchiveSet, DownloadArchiveSetMember
from models.download_manifest import DownloadManifest, DownloadManifestStatus
from models.permission import HiddenEntity, PermEntity
from models.platform import Platform
from models.rom import Rom, RomComponent, RomComponentKind, RomComponentManifestMember


def _headers(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


class _TransferLease:
    def __init__(self, content: bytes, snapshot: str):
        self.size_bytes = len(content)
        self.snapshot = snapshot
        self._content = content
        self.closed = False
        self.iterated = False

    def close(self) -> None:
        self.closed = True

    def iter_chunks(self, start: int, length: int):
        self.iterated = True
        try:
            yield self._content[start : start + length]
        finally:
            self.close()

    async def iter_verified_chunks(self, start: int, length: int):
        for chunk in self.iter_chunks(start, length):
            yield chunk


def _manifest_member_url(manifest: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    member = manifest["members"][0]
    assert isinstance(member, dict)
    download = member["download"]
    assert isinstance(download, str)
    return download, member


def _install_ready_transfer(monkeypatch, content: bytes):
    leases: list[_TransferLease] = []

    async def open_verified(_rom, persisted_member, _invalidate_representation):
        lease = _TransferLease(content, persisted_member.snapshot)
        leases.append(lease)
        return DownloadManifestTransferResult(
            state=DownloadManifestTransferState.READY,
            lease=cast(VerifiedDownloadManifestTransferLease, lease),
        )

    filesystem = db_download_manifest_handler._filesystem_handler
    assert filesystem is not None
    monkeypatch.setattr(
        filesystem, "open_verified_download_manifest_member", open_verified
    )
    return leases


def _set_component_member_size(component_id: int, size_bytes: int) -> None:
    with session.begin() as db:
        member = db.scalar(
            select(RomComponentManifestMember).where(
                RomComponentManifestMember.component_id == component_id
            )
        )
        assert member is not None
        member.size_bytes = size_bytes
        rom_id = db.scalar(
            select(RomComponent.rom_id).where(RomComponent.id == component_id)
        )
        assert rom_id is not None
    prepare_source_evidence(db_download_manifest_handler, rom_id)


class _ManifestFilesystem:
    @staticmethod
    def _evidence(rom, member, capture_id):
        return DownloadManifestMemberEvidence(
            destination=f"Game/{member.relative_path}",
            size_bytes=member.size_bytes,
            sha256=member.sha256,
            snapshot=f'"snapshot-{capture_id}"',
            mtime_ns=member.id,
            device=None,
            inode=None,
            crc32=0,
            block_digests=tuple(
                DownloadManifestBlockEvidence(
                    ordinal=ordinal,
                    byte_length=min(
                        DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
                        member.size_bytes
                        - ordinal * DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
                    ),
                    sha256=member.sha256,
                )
                for ordinal in range(
                    (member.size_bytes + DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES - 1)
                    // DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES
                )
            ),
        )

    def capture_download_manifest_member(self, rom, member, public_id):
        return self._evidence(rom, member, public_id)

    def capture_download_source_version(self, rom, member):
        return self._evidence(rom, member, "source-version")

    def light_revalidate_download_manifest_member(self, _rom, _member, _evidence):
        return "UNCHANGED_BY_LIGHT_CHECK"

    async def open_verified_download_manifest_member(
        self, _rom, persisted_member, _invalidate_representation
    ):
        lease = _TransferLease(b"manifest fixture", persisted_member.snapshot)
        return DownloadManifestTransferResult(
            state=DownloadManifestTransferState.READY,
            lease=cast(VerifiedDownloadManifestTransferLease, lease),
        )


@pytest.fixture
def manifest_components(rom):
    components = []
    for index, kind in enumerate(
        (
            RomComponentKind.BASE,
            RomComponentKind.UPDATE,
            RomComponentKind.DLC,
            RomComponentKind.EXTRA,
        ),
        start=1,
    ):
        component = RomComponent(rom_id=rom.id, relative_path=kind.value, kind=kind)
        component.manifest_members = [
            RomComponentManifestMember(
                relative_path=f"{kind.value}/content-{index}.bin",
                size_bytes=5 * 1024**2 + index,
                sha256=(f"{index:x}" * 64)[:64],
            )
        ]
        components.append(component)
    with session.begin() as db:
        db.add_all(components)
    prepare_source_evidence(db_download_manifest_handler, rom.id)
    return db_rom_handler.get_rom(rom.id).components


@pytest.fixture(autouse=True)
def _isolated_manifest_filesystem(monkeypatch):
    monkeypatch.setattr(
        db_download_manifest_handler, "_filesystem_handler", _ManifestFilesystem()
    )


def test_create_and_retrieve_a_path_free_whole_game_manifest(
    client, access_token, rom, manifest_components
):
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": None},
    )

    assert created.status_code == status.HTTP_201_CREATED
    body = created.json()
    assert body["schema_version"] == 1
    assert [item["component_id"] for item in body["components"]] == sorted(
        component.id for component in manifest_components
    )
    assert [member["size"] for member in body["members"]] == [
        5 * 1024**2 + index for index in range(1, 5)
    ]
    assert all(member["snapshot"].startswith('"') for member in body["members"])
    assert all(
        len(member["file_id"]) == 36 and member["file_id"] != str(component.id)
        for component in manifest_components
        for member in body["members"]
    )
    assert all(
        member["download"]
        == f"/api/download-manifests/{body['id']}/files/{member['file_id']}"
        for member in body["members"]
    )
    assert all(
        forbidden not in created.text
        for forbidden in ("fs_path", "fs_name", "container_path", "/tmp", "Range")
    )

    fetched = client.get(
        f"/api/download-manifests/{body['id']}", headers=_headers(access_token)
    )
    assert fetched.status_code == status.HTTP_200_OK
    assert fetched.json() == body


def test_ps3_whole_folder_manifest_validates_the_shared_inventory_hook(
    client, access_token, rom, monkeypatch
):
    component = RomComponent(
        rom_id=rom.id,
        relative_path="folder-download",
        kind=RomComponentKind.FOLDER,
        manifest_members=[
            RomComponentManifestMember(
                relative_path="PS3_GAME/USRDIR/EBOOT.BIN",
                size_bytes=4_000_000_000,
                sha256="a" * 64,
            )
        ],
    )
    with session.begin() as db:
        platform = db.get(Platform, rom.platform_id)
        assert platform is not None
        platform.slug = "ps3"
        db.add(component)
    prepare_source_evidence(db_download_manifest_handler, rom.id)

    synchronized: list[int] = []

    async def ensure_inventory(current_rom):
        synchronized.append(current_rom.id)

    monkeypatch.setattr(
        download_manifests_endpoint,
        "ensure_shared_download_inventory",
        ensure_inventory,
    )
    response = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"whole_folder": True},
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert synchronized == [rom.id]
    assert (
        response.json()["members"][0]["destination"]
        == "test_rom.zip/PS3_GAME/USRDIR/EBOOT.BIN"
    )
    assert response.json()["standard_delivery"]["source_kind"] == "folder"


def test_shared_inventory_failure_returns_the_existing_safe_manifest_error(
    client, access_token, rom, monkeypatch
):
    with session.begin() as db:
        platform = db.get(Platform, rom.platform_id)
        assert platform is not None
        platform.slug = "ps3"

    async def reject_inventory(_rom):
        raise ValueError("manifest folder inventory is unavailable")

    monkeypatch.setattr(
        download_manifests_endpoint,
        "ensure_shared_download_inventory",
        reject_inventory,
    )
    response = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"whole_folder": True},
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {
        "detail": {"code": "manifest_folder_inventory_unavailable"}
    }


@pytest.mark.parametrize(
    "error",
    [MappedReadError("denied", 1, 1, "denied"), OSError("denied")],
)
def test_shared_inventory_preparation_failure_returns_the_safe_manifest_error(
    client, access_token, rom, monkeypatch, error
):
    async def reject_preparation(_rom):
        raise error

    monkeypatch.setattr(
        download_manifests_endpoint,
        "prepare_shared_download_inventory_if_needed",
        reject_preparation,
    )
    response = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"whole_folder": True},
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {
        "detail": {"code": "manifest_folder_inventory_unavailable"}
    }


def test_small_ps3_folder_prepares_then_uses_the_verified_member_count(
    client, access_token, rom, monkeypatch
):
    with session.begin() as db:
        platform = db.get(Platform, rom.platform_id)
        current_rom = db.get(Rom, rom.id)
        assert platform is not None
        assert current_rom is not None
        platform.slug = "ps3"
        current_rom.fs_size_bytes = 2_830_000_000

    prepared: list[int] = []

    async def prepare_inventory(current_rom):
        prepared.append(current_rom.id)
        component = RomComponent(
            rom_id=current_rom.id,
            relative_path="folder-download",
            kind=RomComponentKind.FOLDER,
            manifest_members=[
                RomComponentManifestMember(
                    relative_path=f"PS3_GAME/USRDIR/file-{number}.bin",
                    size_bytes=1,
                    sha256=f"{number:064x}",
                )
                for number in range(1, 22)
            ],
        )
        with session.begin() as db:
            db.add(component)
        return True

    monkeypatch.setattr(
        download_manifests_endpoint,
        "prepare_shared_download_inventory_if_needed",
        prepare_inventory,
    )

    response = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"whole_folder": True, "prepare_only": True},
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert prepared == [rom.id]


def test_ps3_member_selection_does_not_bypass_missing_inventory(
    client, access_token, rom, monkeypatch
):
    with session.begin() as db:
        platform = db.get(Platform, rom.platform_id)
        assert platform is not None
        platform.slug = "ps3"

    synchronized: list[int] = []

    async def ensure_inventory(current_rom):
        synchronized.append(current_rom.id)

    monkeypatch.setattr(
        download_manifests_endpoint,
        "ensure_shared_download_inventory",
        ensure_inventory,
    )
    response = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"whole_folder": True, "selected_member_ids": [1]},
    )

    assert response.status_code == status.HTTP_409_CONFLICT
    assert synchronized == []


def test_create_policy_manifest_excludes_unselected_optional_member(
    client, access_token, rom
):
    component = RomComponent(
        rom_id=rom.id,
        relative_path="base-policy",
        kind=RomComponentKind.BASE,
        manifest_members=[
            RomComponentManifestMember(
                relative_path="base-policy/required.bin",
                size_bytes=3,
                sha256="a" * 64,
            ),
            RomComponentManifestMember(
                relative_path="base-policy/optional.bin",
                size_bytes=4,
                sha256="b" * 64,
            ),
        ],
    )
    with session.begin() as db:
        db.add(component)
        db.flush()
        archive_set = DownloadArchiveSet(rom_id=rom.id, name="policy")
        archive_set.members = [
            DownloadArchiveSetMember(
                component_id=component.id,
                manifest_member_id=component.manifest_members[0].id,
                position=0,
                required=True,
            ),
            DownloadArchiveSetMember(
                component_id=component.id,
                manifest_member_id=component.manifest_members[1].id,
                position=1,
                required=False,
            ),
        ]
        db.add(archive_set)
        db.flush()
        archive_set_id = archive_set.id
        required_id = component.manifest_members[0].id

    prepare_source_evidence(db_download_manifest_handler, rom.id)

    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={
            "archive_set_id": archive_set_id,
            "selected_member_ids": [required_id],
        },
    )

    assert created.status_code == status.HTTP_201_CREATED
    body = created.json()
    assert [member["size"] for member in body["members"]] == [3]
    assert body["components"] == [{"component_id": component.id, "kind": "base"}]
    assert "fs_path" not in created.text
    assert "download-manifests" in body["members"][0]["download"]


def test_create_policy_manifest_masks_incomplete_selection_before_capture(
    client, access_token, rom
):
    component = RomComponent(
        rom_id=rom.id,
        relative_path="required-policy",
        kind=RomComponentKind.BASE,
        manifest_members=[
            RomComponentManifestMember(
                relative_path="required-policy/content.bin",
                size_bytes=3,
                sha256="a" * 64,
            )
        ],
    )
    with session.begin() as db:
        db.add(component)
        db.flush()
        archive_set = DownloadArchiveSet(rom_id=rom.id, name="required")
        archive_set.members = [
            DownloadArchiveSetMember(
                component_id=component.id,
                manifest_member_id=component.manifest_members[0].id,
                position=0,
                required=True,
            )
        ]
        db.add(archive_set)
        db.flush()
        archive_set_id = archive_set.id

    response = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"archive_set_id": archive_set_id, "selected_member_ids": []},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert response.json() == {"detail": "Invalid download manifest request"}
    assert str(archive_set_id) not in response.text
    assert "required-policy" not in response.text


def test_create_exact_components_rejects_invalid_or_foreign_selection(
    client, access_token, rom, manifest_components
):
    selected = manifest_components[1:3]
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [component.id for component in selected]},
    )
    assert created.status_code == status.HTTP_201_CREATED
    assert [item["component_id"] for item in created.json()["components"]] == [
        component.id for component in selected
    ]

    invalid_payloads: tuple[tuple[dict[str, object], int], ...] = (
        ({"component_ids": []}, status.HTTP_422_UNPROCESSABLE_ENTITY),
        (
            {"component_ids": [selected[0].id, selected[0].id]},
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        ),
        ({"component_ids": [0]}, status.HTTP_422_UNPROCESSABLE_ENTITY),
        ({"component_ids": [999999]}, status.HTTP_409_CONFLICT),
        (
            {"component_ids": None, "source_path": "/nas/private"},
            status.HTTP_422_UNPROCESSABLE_ENTITY,
        ),
    )
    for payload, expected_status in invalid_payloads:
        response = client.post(
            f"/api/roms/{rom.id}/download-manifests",
            headers=_headers(access_token),
            json=payload,
        )
        assert response.status_code == expected_status
        assert "/nas/private" not in response.text


def test_manifest_owner_and_hidden_rom_are_masked_on_get(
    client,
    access_token,
    admin_user,
    viewer_access_token,
    viewer_user,
    rom,
    manifest_components,
):
    db_rom_handler.add_rom_user(rom_id=rom.id, user_id=viewer_user.id)
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(viewer_access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    manifest_id = created["id"]

    foreign = client.get(
        f"/api/download-manifests/{manifest_id}", headers=_headers(access_token)
    )
    assert foreign.status_code == status.HTTP_404_NOT_FOUND
    assert manifest_id not in foreign.text

    with session.begin() as db:
        db.add(
            HiddenEntity(
                entity=PermEntity.ROMS, entity_id=rom.id, user_id=viewer_user.id
            )
        )
    hidden = client.get(
        f"/api/download-manifests/{manifest_id}", headers=_headers(viewer_access_token)
    )
    assert hidden.status_code == status.HTTP_404_NOT_FOUND
    assert hidden.json() == {"detail": "Download manifest not found"}
    assert all(
        value not in hidden.text
        for value in (manifest_id, str(manifest_components[0].id), "snapshot", "/tmp")
    )


def test_standard_delivery_exposes_one_manifest_attachment_and_delegates_safely(
    client, access_token, rom, manifest_components, monkeypatch
):
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    )
    assert created.status_code == status.HTTP_201_CREATED
    payload = created.json()
    attachment = payload["standard_delivery"]["download"]
    assert attachment == f"/api/download-manifests/{payload['id']}/attachment"

    delegated: list[str] = []

    async def deliver(manifest, preflight, mapped_error, range_header, **conditions):
        delegated.extend([manifest.id, type(preflight).__name__, mapped_error.__name__])
        assert range_header is None
        assert conditions == {"if_range": None, "if_match": None}
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    monkeypatch.setattr(
        download_manifests_endpoint, "manifest_attachment_response", deliver
    )
    response = client.get(attachment, headers=_headers(access_token))

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert delegated == [
        payload["id"],
        type(download_manifests_endpoint.db_download_manifest_handler).__name__,
        "_mapped_http_error",
    ]


@pytest.mark.parametrize(
    ("component_path", "member_path", "expected_source_kind"),
    [
        ("single-file-download", "", "file"),
        ("folder-download", "PS3_GAME/USRDIR/EBOOT.BIN", "folder"),
    ],
)
def test_standard_delivery_serializes_manifest_source_kind(
    client,
    access_token,
    rom,
    monkeypatch,
    component_path,
    member_path,
    expected_source_kind,
):
    folder = RomComponent(
        rom_id=rom.id,
        relative_path=component_path,
        kind=RomComponentKind.FOLDER,
        manifest_members=[
            RomComponentManifestMember(
                relative_path=member_path,
                size_bytes=3,
                sha256="a" * 64,
            )
        ],
    )
    with session.begin() as db:
        db.add(folder)
        db.flush()
        member_id = folder.manifest_members[0].id
    prepare_source_evidence(db_download_manifest_handler, rom.id)

    async def ensure_inventory(_rom):
        return None

    monkeypatch.setattr(
        download_manifests_endpoint,
        "ensure_shared_download_inventory",
        ensure_inventory,
    )
    monkeypatch.setattr(
        download_manifests_endpoint,
        "is_shared_download_eligible",
        lambda _rom: True,
    )

    response = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"whole_folder": True, "selected_member_ids": [member_id]},
    )

    assert response.status_code == status.HTTP_201_CREATED
    assert response.json()["standard_delivery"]["source_kind"] == expected_source_kind


@pytest.mark.parametrize(
    ("manifest_status", "expected_status", "expected_code"),
    [
        (DownloadManifestStatus.EXPIRED, status.HTTP_410_GONE, "manifest_expired"),
        (DownloadManifestStatus.REVOKED, status.HTTP_410_GONE, "manifest_revoked"),
        (
            DownloadManifestStatus.SOURCE_CHANGED,
            status.HTTP_409_CONFLICT,
            "manifest_source_changed",
        ),
    ],
)
def test_closed_manifest_states_are_bounded(
    client,
    access_token,
    admin_user,
    rom,
    manifest_components,
    manifest_status,
    expected_status,
    expected_code,
):
    manifest = db_download_manifest_handler.create_manifest(
        admin_user.id, rom.id, [manifest_components[0].id]
    )
    with session.begin() as db:
        persisted = db.scalar(
            select(DownloadManifest).where(DownloadManifest.id == manifest.id)
        )
        persisted.status = manifest_status
        if manifest_status is DownloadManifestStatus.EXPIRED:
            persisted.expires_at = datetime.now(UTC) - timedelta(seconds=1)

    response = client.get(
        f"/api/download-manifests/{manifest.id}", headers=_headers(access_token)
    )
    assert response.status_code == expected_status
    assert response.json() == {"detail": {"code": expected_code}}
    assert manifest.id not in response.text


def test_manifest_member_delivers_original_bytes_with_exact_full_and_range_headers(
    client, access_token, rom, manifest_components, monkeypatch
):
    content = b"original-member-bytes"
    _set_component_member_size(manifest_components[0].id, len(content))
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, member = _manifest_member_url(created)
    leases = _install_ready_transfer(monkeypatch, content)

    full = client.get(url, headers=_headers(access_token))
    assert full.status_code == status.HTTP_200_OK
    assert full.content == content
    assert full.headers["accept-ranges"] == "bytes"
    assert full.headers["content-length"] == str(len(content))
    assert full.headers["content-disposition"].startswith("attachment;")
    assert "zip" not in full.headers["content-type"]
    assert leases[0].closed

    partial = client.get(
        url,
        headers={
            **_headers(access_token),
            "Range": "bytes=3-8",
            "If-Match": member["snapshot"],
        },
    )
    assert partial.status_code == status.HTTP_206_PARTIAL_CONTENT
    assert partial.content == content[3:9]
    assert partial.headers["content-length"] == "6"
    assert partial.headers["content-range"] == f"bytes 3-8/{len(content)}"
    assert leases[1].closed


def test_completed_attributed_full_body_persists_served(monkeypatch):
    lease = _TransferLease(b"complete", '"snapshot"')
    monkeypatch.setattr(
        download_manifests_endpoint.db_download_transfer_handler,
        "mark_served",
        lambda *args: mark_served_calls.append(args),
    )
    mark_served_calls: list[tuple[object, ...]] = []

    chunks = lease_manifest_chunks(
        lease,
        0,
        lease.size_bytes,
        lambda: download_manifests_endpoint.db_download_transfer_handler.mark_served(
            "transfer-id", 7, 42
        ),
    )

    assert b"".join(chunks) == b"complete"
    assert mark_served_calls == [("transfer-id", 7, 42)]
    assert lease.closed


def test_interrupted_attributed_body_does_not_persist_served(monkeypatch):
    class DisconnectingLease(_TransferLease):
        def iter_chunks(self, start: int, length: int):
            yield self._content[:2]
            raise ConnectionError("client disconnected")

    mark_served_calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        download_manifests_endpoint.db_download_transfer_handler,
        "mark_served",
        lambda *args: mark_served_calls.append(args),
    )
    lease = DisconnectingLease(b"complete", '"snapshot"')
    chunks = lease_manifest_chunks(
        lease,
        0,
        lease.size_bytes,
        lambda: download_manifests_endpoint.db_download_transfer_handler.mark_served(
            "transfer-id", 7, 42
        ),
    )

    with pytest.raises(ConnectionError):
        list(chunks)
    assert mark_served_calls == []
    assert lease.closed


def test_completed_range_body_does_not_claim_full_served(monkeypatch):
    mark_served_calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        download_manifests_endpoint.db_download_transfer_handler,
        "mark_served",
        lambda *args: mark_served_calls.append(args),
    )
    lease = _TransferLease(b"complete", '"snapshot"')
    chunks = lease_manifest_chunks(
        lease,
        2,
        3,
    )

    assert b"".join(chunks) == b"mpl"
    assert mark_served_calls == []
    assert lease.closed


@pytest.mark.parametrize(
    "range_header",
    [
        "bytes=",
        "bytes=0-1,2-3",
        "items=0-1",
        "bytes=-0",
        "bytes=999-",
        "bytes=8-3",
        "bytes=18446744073709551616-",
    ],
)
def test_manifest_member_rejects_invalid_ranges_before_opening_transfer(
    client, access_token, rom, manifest_components, monkeypatch, range_header
):
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, member = _manifest_member_url(created)
    if range_header == "bytes=999-":
        range_header = f"bytes={member['size']}-"
    opened = False

    async def open_verified(_rom, _persisted_member, _invalidate_representation):
        nonlocal opened
        opened = True
        raise AssertionError("invalid Range must not open a transfer")

    monkeypatch.setattr(
        download_manifests_endpoint.fs_rom_handler,
        "open_verified_download_manifest_member",
        open_verified,
    )
    response = client.get(
        url,
        headers={
            **_headers(access_token),
            "Range": range_header,
            "If-Match": member["snapshot"],
        },
    )

    assert response.status_code == status.HTTP_416_RANGE_NOT_SATISFIABLE
    assert response.headers["content-range"] == f"bytes */{member['size']}"
    assert not opened


@pytest.mark.parametrize(
    "if_match",
    ['W/"strong"', '"first", "second"', '"stale"'],
)
def test_manifest_member_rejects_non_exact_resume_validators_before_opening_transfer(
    client, access_token, rom, manifest_components, monkeypatch, if_match
):
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, _member = _manifest_member_url(created)
    opened = False

    async def open_verified(_rom, _persisted_member, _invalidate_representation):
        nonlocal opened
        opened = True
        raise AssertionError("invalid If-Match must not open a transfer")

    monkeypatch.setattr(
        download_manifests_endpoint.fs_rom_handler,
        "open_verified_download_manifest_member",
        open_verified,
    )
    headers = {**_headers(access_token), "Range": "bytes=0-"}
    if if_match is not None:
        headers["If-Match"] = if_match
    response = client.get(url, headers=headers)

    assert response.status_code == status.HTTP_412_PRECONDITION_FAILED
    assert response.json() == {"detail": {"code": "snapshot_mismatch"}}
    assert not opened


@pytest.mark.parametrize("if_match", [None, "*"])
def test_manifest_member_allows_current_or_wildcard_range_preconditions(
    client, access_token, rom, manifest_components, monkeypatch, if_match
):
    _set_component_member_size(manifest_components[0].id, len(b"range"))
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, _member = _manifest_member_url(created)
    _install_ready_transfer(monkeypatch, b"range")
    headers = {**_headers(access_token), "Range": "bytes=0-"}
    if if_match is not None:
        headers["If-Match"] = if_match

    response = client.get(url, headers=headers)

    assert response.status_code == status.HTTP_206_PARTIAL_CONTENT
    assert response.content == b"range"


def test_manifest_member_source_change_has_no_lease_or_source_bytes(
    client, access_token, rom, manifest_components, monkeypatch
):
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, member = _manifest_member_url(created)
    source_bytes = b"private-source-bytes"
    opened = 0

    async def changed_source(_rom, _persisted_member, _invalidate_representation):
        nonlocal opened
        opened += 1
        return DownloadManifestTransferResult(
            state=DownloadManifestTransferState.SOURCE_CHANGED
        )

    filesystem = db_download_manifest_handler._filesystem_handler
    assert filesystem is not None
    monkeypatch.setattr(
        filesystem, "open_verified_download_manifest_member", changed_source
    )
    response = client.get(
        url,
        headers={
            **_headers(access_token),
            "Range": "bytes=0-",
            "If-Match": member["snapshot"],
        },
    )

    assert response.status_code == status.HTTP_412_PRECONDITION_FAILED
    assert response.json() == {"detail": {"code": "source_changed"}}
    assert opened == 1
    assert source_bytes not in response.content


def test_manifest_member_rejects_mismatched_validator_for_full_transfer(
    client, access_token, rom, manifest_components, monkeypatch
):
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, _member = _manifest_member_url(created)

    async def open_verified(_rom, _persisted_member, _invalidate_representation):
        raise AssertionError("mismatched validator must not open a transfer")

    monkeypatch.setattr(
        download_manifests_endpoint.fs_rom_handler,
        "open_verified_download_manifest_member",
        open_verified,
    )
    response = client.get(
        url,
        headers={**_headers(access_token), "If-Match": 'W/"stale"'},
    )

    assert response.status_code == status.HTTP_412_PRECONDITION_FAILED
    assert response.json() == {"detail": {"code": "snapshot_mismatch"}}


def test_manifest_member_masks_foreign_and_hidden_rom_before_source_access(
    client,
    access_token,
    viewer_access_token,
    viewer_user,
    rom,
    manifest_components,
    monkeypatch,
):
    db_rom_handler.add_rom_user(rom_id=rom.id, user_id=viewer_user.id)
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(viewer_access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, _member = _manifest_member_url(created)

    async def open_verified(_rom, _persisted_member, _invalidate_representation):
        raise AssertionError("masked requests must not access a source")

    monkeypatch.setattr(
        download_manifests_endpoint.fs_rom_handler,
        "open_verified_download_manifest_member",
        open_verified,
    )
    foreign = client.get(url, headers=_headers(access_token))
    assert foreign.status_code == status.HTTP_404_NOT_FOUND
    assert foreign.json() == {"detail": "Download manifest not found"}

    with session.begin() as db:
        db.add(
            HiddenEntity(
                entity=PermEntity.ROMS, entity_id=rom.id, user_id=viewer_user.id
            )
        )
    hidden = client.get(url, headers=_headers(viewer_access_token))
    assert hidden.status_code == status.HTTP_404_NOT_FOUND
    assert hidden.json() == {"detail": "Download manifest not found"}


@pytest.mark.parametrize(
    "size,start,end",
    [
        (5 * 1024**3, 4 * 1024**3, 5 * 1024**3 - 1),
        (80 * 1024**3, 79 * 1024**3, 80 * 1024**3 - 1),
        (120 * 1024**3, 119 * 1024**3, 120 * 1024**3 - 1),
        (2**64 - 1, 2**64 - 2, 2**64 - 2),
    ],
)
def test_manifest_range_bounds_preserve_large_u64_values(size, start, end):
    assert download_manifests_endpoint._transfer_range_bounds(
        f"bytes={start}-{end}", size
    ) == (start, end)


@pytest.mark.parametrize(
    "manifest_status,expected_status,expected_code",
    [
        (DownloadManifestStatus.EXPIRED, status.HTTP_410_GONE, "manifest_expired"),
        (DownloadManifestStatus.REVOKED, status.HTTP_410_GONE, "manifest_revoked"),
        (
            DownloadManifestStatus.SOURCE_CHANGED,
            status.HTTP_409_CONFLICT,
            "manifest_source_changed",
        ),
    ],
)
def test_manifest_member_masks_closed_lifecycle_before_source_access(
    client,
    access_token,
    rom,
    manifest_components,
    monkeypatch,
    manifest_status,
    expected_status,
    expected_code,
):
    created = client.post(
        f"/api/roms/{rom.id}/download-manifests",
        headers=_headers(access_token),
        json={"component_ids": [manifest_components[0].id]},
    ).json()
    url, _member = _manifest_member_url(created)
    with session.begin() as db:
        persisted = db.scalar(
            select(DownloadManifest).where(DownloadManifest.id == created["id"])
        )
        assert persisted is not None
        persisted.status = manifest_status

    async def open_verified(_rom, _persisted_member, _invalidate_representation):
        raise AssertionError("closed manifests must not access source bytes")

    monkeypatch.setattr(
        download_manifests_endpoint.fs_rom_handler,
        "open_verified_download_manifest_member",
        open_verified,
    )
    response = client.get(url, headers=_headers(access_token))
    assert response.status_code == expected_status
    assert response.json() == {"detail": {"code": expected_code}}
