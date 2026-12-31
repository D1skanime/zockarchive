"""Bounded read-only fixtures for scan regression tests."""

import json
import subprocess
import sys

import pytest

from handler.database.base_handler import sync_session

PREFIX = """
from tools.phase34_target_guard import validate_target
validate_target()
import startup
from handler.database.scan_operations_handler import DBScanOperationsHandler
repository=DBScanOperationsHandler()
"""


def child(source, payload, *, timeout=35):
    process = subprocess.Popen(
        [sys.executable, "-c", PREFIX + source],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        close_fds=True,
    )
    try:
        stdout, stderr = process.communicate(json.dumps(payload), timeout=timeout)
    except subprocess.TimeoutExpired:
        process.terminate()
        try:
            process.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate(timeout=3)
        pytest.fail("bounded child scenario deadline")
    assert process.returncode == 0, (stdout + stderr)[-3000:]
    return stdout


def use_reviewable_cartridge_mapping(command):
    """Use one real read-only cartridge for worker inventory admission."""
    from models.storage import PlatformStorageMapping

    with sync_session.begin() as session:
        mapping = session.get(
            PlatformStorageMapping, command["commands"][0]["mapping_id"]
        )
        mapping.relative_path = "GB GameBoy"
        mapping.platform.slug = "genesis"
        mapping.platform.fs_slug = "genesis"


def prepare_description_inventory(bound, provider, tmp_path, monkeypatch):
    import os

    from handler.database.scan_inventory_state import InventoryBinding
    from models.rom import Rom
    from models.storage import PlatformStorageMapping

    root = tmp_path / "PC" / "Collection"
    root.mkdir(parents=True)
    if provider == "steam":
        game = root / "Game"
        game.mkdir()
        (game / "setup.exe").write_bytes(b"installer")
        (game / "payload.bin").write_bytes(b"payload")
        name = "Game"
    else:
        name = "Game.sfc"
        (root / name).write_bytes(b"cartridge")
    original_access = os.access
    monkeypatch.setattr(
        os,
        "access",
        lambda path, mode: False if mode == os.W_OK else original_access(path, mode),
    )
    with sync_session.begin() as session:
        row = session.get(Rom, bound.rom_id)
        mapping = session.get(PlatformStorageMapping, bound.mapping_id)
        mapping.storage_root.container_path = str(tmp_path)
        mapping.relative_path = "PC/Collection"
        row.fs_path = "PC/Collection"
        row.fs_name = name
        row.platform.slug = "win" if provider == "steam" else "snes"
        row.manual_metadata = {"descriptions": {"en": "Protected English"}}
        row.summary = "Legacy summary"
        session.flush()
        bound = InventoryBinding.from_mapping(
            mapping, row, name, bound.policy_fingerprint
        )
    return bound


def assert_existing_platform_skipped(
    final, mapping_calls, finalizations, observed, bound
):
    from handler.database import db_rom_handler

    assert final["scan_stats"].get("provider_requests", 0) == 0
    assert mapping_calls == []
    assert finalizations == []
    assert observed == []
    durable = db_rom_handler.get_rom(bound.rom_id)
    assert durable.summary == "Legacy summary"
    assert durable.manual_metadata == {"descriptions": {"en": "Protected English"}}


def flat_game_source():
    from handler.filesystem.roms_handler import FSRom

    result: FSRom = {
        "fs_name": "Game",
        "flat": True,
        "nested": False,
        "files": [],
        "crc_hash": "",
        "md5_hash": "",
        "sha1_hash": "",
        "ra_hash": "",
    }
    return result


def identity(rom):
    return dict(
        mapping_id=1,
        storage_root_id=1,
        mapping_relative_path="PC",
        mapping_revision=1,
        binding_digest="a" * 64,
        game_relative_path="Collection/Game",
        path_digest="b" * 64,
        rom_id=rom.id,
        rom_incarnation=rom.incarnation_token,
        inventory_version=1,
        classifier_version=1,
        policy_fingerprint="c" * 64,
        identity_digest="d" * 64,
    )
