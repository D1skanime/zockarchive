"""Database regression contracts for descriptor-backed mapped rename recovery."""

from sqlalchemy import select

from handler.database.base_handler import sync_session
from handler.database.rom_source_identity_handler import (
    SourceDirectoryIdentity,
    persist_completed_identity,
    rebind_missing_source_identity,
    resolve_rebindable_missing,
)
from models.platform import Platform
from models.rom import Rom, RomSourceDirectoryIdentity
from models.storage import StorageRoot


def _missing_rom_with_identity(
    *, device: int = 64768, inode: int = 541965
) -> tuple[int, SourceDirectoryIdentity]:
    """Create a missing mapped folder whose prior descriptor fact is trusted."""
    with sync_session.begin() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        root = StorageRoot(
            name="source identity fixture", container_path="/synthetic/source-identity"
        )
        session.add(root)
        session.flush()
        platform = Platform(
            name="PS3 source identity", slug="ps3-source-identity", fs_slug="ps3"
        )
        session.add(platform)
        session.flush()
        rom = Rom(
            platform_id=platform.id,
            fs_name="Rename Baseline BCES00065",
            fs_name_no_tags="Rename Baseline BCES00065",
            fs_name_no_ext="Rename Baseline BCES00065",
            fs_extension="",
            fs_path="PS3",
            fs_size_bytes=3,
            name="Rename Baseline",
        )
        session.add(rom)
        session.flush()
        identity = SourceDirectoryIdentity(
            storage_root_id=root.id, device=device, inode=inode
        )
        assert (
            persist_completed_identity(rom.id, identity, session=session).state
            == "active_variant"
        )
        rom.missing_from_fs = True
        session.flush()
        return rom.id, identity


def test_descriptor_identity_rebinds_missing_rom_for_spaces_to_dots_rename():
    rom_id, identity = _missing_rom_with_identity()

    rebound = rebind_missing_source_identity(
        identity,
        fs_name="Rename.Baseline.BCES00065",
        fs_path="PS3",
    )

    assert rebound is not None and rebound.id == rom_id
    assert not rebound.missing_from_fs
    assert rebound.fs_name == "Rename.Baseline.BCES00065"
    assert rebound.fs_path == "PS3"
    with sync_session() as session:
        persisted = session.get(Rom, rom_id)
        assert persisted is not None
        assert not persisted.missing_from_fs
        assert persisted.fs_name == "Rename.Baseline.BCES00065"
        assert persisted.fs_path == "PS3"


def test_active_descriptor_owner_cannot_be_rebound():
    _, identity = _missing_rom_with_identity()
    assert rebind_missing_source_identity(identity, fs_name="first", fs_path="PS3")

    assert (
        rebind_missing_source_identity(identity, fs_name="second", fs_path="PS3")
        is None
    )


def test_descriptor_recovery_requires_exact_unique_proof():
    _, identity = _missing_rom_with_identity()

    assert (
        resolve_rebindable_missing(
            SourceDirectoryIdentity(
                storage_root_id=identity.storage_root_id,
                device=identity.device,
                inode=identity.inode + 1,
            )
        ).state
        == "historical_unproven"
    )
    assert resolve_rebindable_missing(None).state == "ambiguous_or_absent"
    assert (
        rebind_missing_source_identity(None, fs_name="ignored", fs_path="PS3") is None
    )
    with sync_session() as session:
        record = session.scalar(select(RomSourceDirectoryIdentity))
        assert record is not None
        assert (record.storage_root_id, record.device, record.inode) == (
            identity.storage_root_id,
            identity.device,
            identity.inode,
        )
