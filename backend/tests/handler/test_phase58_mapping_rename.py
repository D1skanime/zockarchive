"""Physical-proof regression coverage for mapped directory renames."""

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from handler import scan_mapping_identity_recovery as recovery
from handler.filesystem.roms_handler import FSRomsHandler
from models.storage import PlatformStorageMapping, StorageRoot


def _mapping(root_path: Path) -> PlatformStorageMapping:
    root = StorageRoot(
        id=31,
        name="rename fixture",
        container_path=str(root_path),
        active=True,
        mode="external_read_only",
    )
    mapping = PlatformStorageMapping(
        id=24,
        platform_id=10,
        storage_root_id=root.id,
        relative_path="PS3",
        version=7,
    )
    mapping.storage_root = root
    return mapping


def test_real_mapped_directory_identity_survives_spaces_to_dots_rename(
    tmp_path: Path, monkeypatch
):
    game = tmp_path / "PS3" / "Uncharted Drakes Fortune BCES00065"
    game.mkdir(parents=True)
    access = os.access
    monkeypatch.setattr(
        os,
        "access",
        lambda path, mode: False if mode == os.W_OK else access(path, mode),
    )
    handler = FSRomsHandler.for_mapping(_mapping(tmp_path))

    baseline = handler.source_directory_identity("Uncharted Drakes Fortune BCES00065")
    os.rename(game, game.with_name("Uncharted.Drakes.Fortune.BCES00065"))
    renamed = handler.source_directory_identity("Uncharted.Drakes.Fortune.BCES00065")

    assert baseline is not None and renamed == baseline
    assert baseline["storage_root_id"] == 31
    assert baseline["inode"] > 0 and baseline["device"] >= 0


def test_unproven_nested_entry_never_rebinds_from_name_or_metadata(monkeypatch):
    fallback = Mock(return_value=None)
    entry = {
        "fs_name": "Same Title (BCES00065)",
        "nested": True,
        "logical_fs_path": "PS3",
    }
    monkeypatch.setattr(
        recovery, "rebind_missing_source_identity", Mock(return_value=None)
    )
    legacy = SimpleNamespace(
        id=7068,
        missing_from_fs=True,
        fs_name="Same Title (BCES00065)",
        fs_path="PS3",
    )

    resolved, rebound = recovery.recover_mapping_identity(
        True, None, legacy, entry, fallback
    )

    assert resolved is None and not rebound
    assert "mapping_nested_proof_state" not in entry
    fallback.assert_called_once_with(legacy, entry)
