from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from tests.conftest import session

from handler.database.download_manifests_handler import DBDownloadManifestsHandler
from handler.database.download_source_evidence_preparation import (
    prepare_source_evidence,
)
from handler.download_manifest_evidence_contract import (
    DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,
)
from handler.filesystem.download_manifest_transfer import (
    DownloadManifestBlockEvidence,
    DownloadManifestMemberEvidence,
)
from models.download_archive_set import DownloadArchiveSet, DownloadArchiveSetMember
from models.download_manifest import DownloadManifest, DownloadManifestStatus
from models.rom import Rom, RomComponent, RomComponentKind, RomComponentManifestMember


class FakeManifestFilesystem:
    def __init__(self):
        self.captured: list[tuple[int, str]] = []
        self.light_checks: list[int] = []
        self.changed_member_ids: set[int] = set()

    def capture_download_manifest_member(self, rom, member, public_id):
        self.captured.append((member.id, public_id))
        return DownloadManifestMemberEvidence(
            destination=f"{rom.fs_name}/{member.relative_path}",
            size_bytes=member.size_bytes,
            sha256=member.sha256,
            snapshot=f'"snapshot-{public_id}"',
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

    def capture_download_source_version(self, rom, member):
        return self.capture_download_manifest_member(rom, member, "source-version")

    def light_revalidate_download_manifest_member(self, _rom, member, _evidence):
        self.light_checks.append(member.id)
        return (
            "SOURCE_CHANGED"
            if member.id in self.changed_member_ids
            else "UNCHANGED_BY_LIGHT_CHECK"
        )

    async def open_verified_download_manifest_member(
        self, _rom, _persisted_member, _invalidate_representation
    ):
        raise AssertionError("manifest creation must not open a transfer")


@pytest.fixture(autouse=True)
def _prepare_scanned_source_evidence(monkeypatch):
    """Prime each fixture through the scanner-owned evidence lifecycle."""
    original = DBDownloadManifestsHandler.create_manifest

    def create_manifest(handler, user_id, rom_id, component_ids, **kwargs):
        prepare_source_evidence(handler, rom_id)
        return original(handler, user_id, rom_id, component_ids, **kwargs)

    monkeypatch.setattr(DBDownloadManifestsHandler, "create_manifest", create_manifest)


def _component(rom_id, kind, suffix):
    component = RomComponent(
        rom_id=rom_id,
        relative_path=f"{kind.value}-{suffix}",
        kind=kind,
    )
    component.manifest_members = [
        RomComponentManifestMember(
            relative_path=f"{kind.value}-{suffix}/content.bin",
            size_bytes=5 * 1024**2,
            sha256="a" * 64,
        )
    ]
    return component


def test_create_manifest_selects_downloadable_components_atomically(admin_user, rom):
    selected = [
        _component(rom.id, RomComponentKind.BASE, "one"),
        _component(rom.id, RomComponentKind.UPDATE, "two"),
        _component(rom.id, RomComponentKind.DLC, "three"),
        _component(rom.id, RomComponentKind.EXTRA, "four"),
    ]
    hotfix = _component(rom.id, RomComponentKind.HOTFIX, "five")
    with session.begin() as db:
        db.add_all([*selected, hotfix])

    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    manifest = handler.create_manifest(admin_user.id, rom.id, None)

    assert [item.component_id for item in manifest.components] == sorted(
        item.id for item in [*selected, hotfix]
    )
    assert [
        member.size_bytes for item in manifest.components for member in item.members
    ] == [5 * 1024**2] * 5
    assert [member_id for member_id, _public_id in filesystem.captured] == sorted(
        member_id for member_id, _public_id in filesystem.captured
    )
    assert {member_id for member_id, _capture_id in filesystem.captured} == {
        component.manifest_members[0].id for component in [*selected, hotfix]
    }
    with session() as db:
        assert db.scalar(
            select(DownloadManifest).where(DownloadManifest.id == manifest.id)
        )


def test_create_manifest_allows_explicit_file_selection_without_archive_policy(
    admin_user, rom
):
    component = _component(rom.id, RomComponentKind.BASE, "files")
    component.manifest_members.append(
        RomComponentManifestMember(
            relative_path="base-files/optional.bin",
            size_bytes=7,
            sha256="b" * 64,
        )
    )
    with session.begin() as db:
        db.add(component)
        db.flush()
        selected_id = component.manifest_members[0].id

    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    manifest = handler.create_manifest(
        admin_user.id,
        rom.id,
        [component.id],
        selected_member_ids=[selected_id],
    )

    assert [member.manifest_member_id for member in manifest.components[0].members] == [
        selected_id
    ]
    assert {member_id for member_id, _capture_id in filesystem.captured} == {
        member.id for member in component.manifest_members
    }


def test_create_manifest_whole_folder_captures_exact_selected_members(admin_user, rom):
    folder = _component(rom.id, RomComponentKind.FOLDER, "library")
    folder.manifest_members.extend(
        [
            RomComponentManifestMember(
                relative_path="folder-library/optional-one.bin",
                size_bytes=7,
                sha256="b" * 64,
            ),
            RomComponentManifestMember(
                relative_path="folder-library/optional-two.bin",
                size_bytes=11,
                sha256="c" * 64,
            ),
        ]
    )
    with session.begin() as db:
        db.add(folder)
        db.flush()
        selected_ids = [
            folder.manifest_members[0].id,
            folder.manifest_members[2].id,
        ]

    filesystem = FakeManifestFilesystem()
    manifest = DBDownloadManifestsHandler(filesystem).create_manifest(
        admin_user.id,
        rom.id,
        None,
        selected_member_ids=selected_ids,
        whole_folder=True,
    )

    manifest_ids = [
        member.manifest_member_id
        for component in manifest.components
        for member in component.members
    ]
    assert set(manifest_ids) == set(selected_ids)
    assert {member_id for member_id, _capture_id in filesystem.captured} == {
        member.id for member in folder.manifest_members
    }


def test_create_manifest_whole_folder_rejects_empty_selection_after_evidence_preparation(
    admin_user, rom
):
    folder = _component(rom.id, RomComponentKind.FOLDER, "empty")
    with session.begin() as db:
        db.add(folder)

    filesystem = FakeManifestFilesystem()
    with pytest.raises(ValueError):
        DBDownloadManifestsHandler(filesystem).create_manifest(
            admin_user.id,
            rom.id,
            None,
            selected_member_ids=[],
            whole_folder=True,
        )
    assert [member_id for member_id, _capture_id in filesystem.captured] == [
        folder.manifest_members[0].id
    ]


def test_create_manifest_enforces_archive_set_and_captures_only_selected_members(
    admin_user, rom
):
    component = _component(rom.id, RomComponentKind.BASE, "policy")
    component.manifest_members.append(
        RomComponentManifestMember(
            relative_path="base/policy-optional.bin",
            size_bytes=7,
            sha256="b" * 64,
        )
    )
    with session.begin() as db:
        db.add(component)
        db.flush()
        archive_set = DownloadArchiveSet(rom_id=rom.id, name="complete")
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
        optional_id = component.manifest_members[1].id

    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    manifest = handler.create_manifest(
        admin_user.id,
        rom.id,
        None,
        archive_set_id=archive_set_id,
        selected_member_ids=[required_id],
    )

    assert [item.component_id for item in manifest.components] == [component.id]
    assert [item.manifest_member_id for item in manifest.components[0].members] == [
        required_id
    ]
    assert {member_id for member_id, _capture_id in filesystem.captured} == {
        required_id,
        optional_id,
    }


@pytest.mark.parametrize(
    "selected_member_ids",
    [[], [999999], [1, 1]],
)
def test_create_manifest_rejects_incomplete_or_unknown_policy_selection_after_evidence_preparation(
    admin_user, rom, selected_member_ids
):
    component = _component(rom.id, RomComponentKind.BASE, "required")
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
        required_id = component.manifest_members[0].id

    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    with pytest.raises(ValueError):
        handler.create_manifest(
            admin_user.id,
            rom.id,
            None,
            archive_set_id=archive_set_id,
            selected_member_ids=selected_member_ids,
        )
    assert [member_id for member_id, _capture_id in filesystem.captured] == [
        required_id
    ]
    with pytest.raises(ValueError):
        handler.create_manifest(
            admin_user.id,
            rom.id,
            None,
            archive_set_id=archive_set_id,
            selected_member_ids=[],
        )
    assert [member_id for member_id, _capture_id in filesystem.captured] == [
        required_id
    ]


def test_create_manifest_rejects_duplicate_foreign_and_empty_components(
    admin_user, viewer_user, rom
):
    good = _component(rom.id, RomComponentKind.BASE, "one")
    foreign_rom = Rom(
        platform_id=rom.platform_id,
        name="foreign",
        slug="foreign",
        fs_name="foreign",
        fs_name_no_tags="foreign",
        fs_name_no_ext="foreign",
        fs_extension="",
        fs_path=rom.fs_path,
    )
    empty = RomComponent(
        rom_id=rom.id,
        relative_path="extra-empty",
        kind=RomComponentKind.EXTRA,
    )
    with session.begin() as db:
        db.add_all([good, foreign_rom, empty])
        db.flush()
        foreign = _component(foreign_rom.id, RomComponentKind.DLC, "foreign")
        db.add(foreign)
    handler = DBDownloadManifestsHandler(FakeManifestFilesystem())

    for component_ids in ([good.id, good.id], [foreign.id], [empty.id]):
        with pytest.raises(ValueError):
            handler.create_manifest(admin_user.id, rom.id, component_ids)
    assert (
        handler.create_manifest(viewer_user.id, rom.id, [good.id]).user_id
        == viewer_user.id
    )


def test_get_manifest_is_owner_scoped_and_uses_only_light_checks(
    admin_user, viewer_user, rom
):
    component = _component(rom.id, RomComponentKind.BASE, "one")
    with session.begin() as db:
        db.add(component)
    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    manifest = handler.create_manifest(admin_user.id, rom.id, [component.id])

    assert handler.get_manifest(manifest.id, viewer_user.id) is None
    loaded = handler.get_manifest(manifest.id, admin_user.id)
    assert loaded is not None
    assert filesystem.light_checks == [component.manifest_members[0].id]
    assert [member_id for member_id, _capture_id in filesystem.captured] == [
        component.manifest_members[0].id
    ]

    filesystem.changed_member_ids.add(component.manifest_members[0].id)
    assert (
        handler.get_manifest(manifest.id, admin_user.id).status
        is DownloadManifestStatus.SOURCE_CHANGED
    )


def test_expiry_precedes_source_change_and_revocation_is_closed(admin_user, rom):
    component = _component(rom.id, RomComponentKind.BASE, "one")
    with session.begin() as db:
        db.add(component)
    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    manifest = handler.create_manifest(admin_user.id, rom.id, [component.id])
    manifest_id = manifest.id
    manifest.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    with session.begin() as db:
        db.merge(manifest)
    assert (
        handler.get_manifest(manifest_id, admin_user.id).status
        is DownloadManifestStatus.EXPIRED
    )
    assert filesystem.light_checks == []
    active = handler.create_manifest(admin_user.id, rom.id, [component.id])
    assert handler.revoke_manifest(active.id, admin_user.id)
    assert (
        handler.get_manifest(active.id, admin_user.id).status
        is DownloadManifestStatus.REVOKED
    )


def test_transfer_manifest_member_is_scoped_to_owner_manifest_and_public_member(
    admin_user, viewer_user, rom
):
    first_component = _component(rom.id, RomComponentKind.BASE, "first")
    second_component = _component(rom.id, RomComponentKind.DLC, "second")
    with session.begin() as db:
        db.add_all([first_component, second_component])

    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    first_manifest = handler.create_manifest(
        admin_user.id, rom.id, [first_component.id]
    )
    second_manifest = handler.create_manifest(
        admin_user.id, rom.id, [second_component.id]
    )
    first_member = first_manifest.components[0].members[0]
    second_member = second_manifest.components[0].members[0]

    resolved = handler.get_transfer_manifest_member(
        first_manifest.id, admin_user.id, first_member.public_id
    )

    assert resolved is not None
    assert resolved.public_id == first_member.public_id
    assert resolved.component.component_id == first_component.id
    assert resolved.manifest_member_id == first_component.manifest_members[0].id
    assert resolved.component.manifest.rom_id == rom.id
    assert resolved.component.manifest.status is DownloadManifestStatus.VALID
    assert (
        handler.get_transfer_manifest_member(
            first_manifest.id, viewer_user.id, first_member.public_id
        )
        is None
    )
    assert (
        handler.get_transfer_manifest_member(
            first_manifest.id, admin_user.id, second_member.public_id
        )
        is None
    )
    assert (
        handler.get_transfer_manifest_member(
            first_manifest.id, admin_user.id, str(first_member.id)
        )
        is None
    )
    assert filesystem.light_checks == []


@pytest.mark.parametrize(
    ("status", "expired"),
    [
        (DownloadManifestStatus.REVOKED, False),
        (DownloadManifestStatus.SOURCE_CHANGED, False),
        (DownloadManifestStatus.VALID, True),
    ],
)
def test_transfer_manifest_member_preserves_lifecycle_without_light_revalidation(
    admin_user, rom, status, expired
):
    component = _component(rom.id, RomComponentKind.BASE, "lifecycle")
    with session.begin() as db:
        db.add(component)

    filesystem = FakeManifestFilesystem()
    handler = DBDownloadManifestsHandler(filesystem)
    manifest = handler.create_manifest(admin_user.id, rom.id, [component.id])
    member = manifest.components[0].members[0]
    if expired:
        manifest.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    else:
        manifest.status = status
    with session.begin() as db:
        db.merge(manifest)

    resolved = handler.get_transfer_manifest_member(
        manifest.id, admin_user.id, member.public_id
    )

    assert resolved is not None
    expected_status = DownloadManifestStatus.EXPIRED if expired else status
    assert resolved.component.manifest.status is expected_status
    assert filesystem.light_checks == []
