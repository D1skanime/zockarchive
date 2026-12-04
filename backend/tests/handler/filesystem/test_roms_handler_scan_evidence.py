"""Regression contracts for bounded PS3 scan evidence reads."""

import asyncio
import os
import struct
from contextlib import contextmanager
from pathlib import Path

import pytest

from exceptions.storage_exceptions import (
    MissingStorageTargetError,
    StoragePolicyDenied,
    UnsafeSymlinkError,
)
from exceptions.storage_read import StaleMappedReadError
from handler.filesystem.roms_handler import FSRomsHandler
from handler.filesystem.storage_access import ReadCapability
from handler.filesystem.storage_policy import StorageOperation
from handler.metadata.ps3_title_id import (
    extract_title_id_from_sfo,
    resolve_ps3_title_id,
)
from handler.storage.read_context import MappingReadContext
from models.storage import PlatformStorageMapping, StorageRoot


@pytest.fixture(autouse=True)
def readonly_mapped_root(monkeypatch: pytest.MonkeyPatch):
    """Model the read-only external root contract without bypassing descriptors."""
    access = os.access
    monkeypatch.setattr(
        os,
        "access",
        lambda path, mode: False if mode == os.W_OK else access(path, mode),
    )


def _sfo_with_title_id(title_id: str) -> bytes:
    key = b"TITLE_ID\0"
    value = title_id.encode("ascii") + b"\0"
    key_start = 20 + 16
    data_start = key_start + len(key)
    return b"".join(
        (
            struct.pack("<4sIIII", b"\0PSF", 0x101, key_start, data_start, 1),
            struct.pack("<HHIII", 0, 0, len(value), len(value), 0),
            key,
            value,
        )
    )


def _mapped_handler(tmp_path: Path) -> tuple[FSRomsHandler, Path]:
    root_path = tmp_path / "library"
    (root_path / "PS3").mkdir(parents=True)
    root = StorageRoot(
        id=31,
        name="PS3 fixture",
        container_path=str(root_path),
        active=True,
        mode="external_read_only",
    )
    mapping = PlatformStorageMapping(
        id=41,
        platform_id=10,
        storage_root_id=root.id,
        relative_path="PS3",
        version=7,
    )
    mapping.storage_root = root
    return FSRomsHandler.for_mapping(mapping), root_path / "PS3"


def _write_sfo(game: Path, payload: bytes) -> None:
    sfo = game / "PS3_GAME" / "PARAM.SFO"
    sfo.parent.mkdir(parents=True)
    sfo.write_bytes(payload)


def test_reads_valid_sfo_through_real_mapped_read_capability(tmp_path: Path):
    handler, platform_root = _mapped_handler(tmp_path)
    _write_sfo(
        platform_root / "The Last of Us (BCES01693)", _sfo_with_title_id("BCES-01693")
    )

    payload = asyncio.run(
        handler.read_ps3_param_sfo(
            rom_fs_path="PS3", rom_fs_name="The Last of Us (BCES01693)"
        )
    )

    assert payload == _sfo_with_title_id("BCES-01693")
    evidence = resolve_ps3_title_id(payload, "The Last of Us (BCES01693)")
    assert evidence.serial == "BCES01693" and not evidence.conflict


def test_sfo_stream_is_requested_with_the_exact_bounded_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    handler, platform_root = _mapped_handler(tmp_path)
    _write_sfo(platform_root / "Game (BCES01693)", _sfo_with_title_id("BCES01693"))
    requested: list[int] = []
    original = ReadCapability.binary_file

    class ObservedFile:
        def __init__(self, source):
            self.source = source

        def read(self, size: int = -1) -> bytes:
            requested.append(size)
            return self.source.read(size)

    @contextmanager
    def observed_binary_file(capability):
        with original(capability) as source:
            yield ObservedFile(source)

    monkeypatch.setattr(ReadCapability, "binary_file", observed_binary_file)
    payload = asyncio.run(
        handler.read_ps3_param_sfo(rom_fs_path="PS3", rom_fs_name="Game (BCES01693)")
    )

    assert payload == _sfo_with_title_id("BCES01693")
    assert requested == [64 * 1024 + 1]


def test_missing_or_oversized_sfo_is_optional_non_evidence(tmp_path: Path):
    handler, platform_root = _mapped_handler(tmp_path)
    (platform_root / "No SFO (BCES01693)").mkdir()
    _write_sfo(platform_root / "Too Large (BCES01693)", b"x" * (64 * 1024 + 1))

    missing = asyncio.run(
        handler.read_ps3_param_sfo(rom_fs_path="PS3", rom_fs_name="No SFO (BCES01693)")
    )
    oversized = asyncio.run(
        handler.read_ps3_param_sfo(
            rom_fs_path="PS3", rom_fs_name="Too Large (BCES01693)"
        )
    )

    assert missing is None
    assert oversized is not None
    assert len(oversized) == 64 * 1024 + 1
    assert extract_title_id_from_sfo(oversized) is None
    assert (
        resolve_ps3_title_id(oversized, "Too Large (BCES01693)").serial == "BCES01693"
    )


@pytest.mark.parametrize(
    "failure", [StoragePolicyDenied("read", "external", "safe"), UnsafeSymlinkError()]
)
def test_only_missing_sfo_is_suppressed(tmp_path: Path, monkeypatch, failure):
    handler, _ = _mapped_handler(tmp_path)

    def fail_open(_relative_path: str):
        raise failure

    monkeypatch.setattr(handler, "open_rom_read", fail_open)
    with pytest.raises(type(failure)):
        asyncio.run(handler.read_ps3_param_sfo(rom_fs_path="PS3", rom_fs_name="Game"))


def test_missing_storage_target_is_the_only_suppressed_storage_error(
    tmp_path: Path, monkeypatch
):
    handler, _ = _mapped_handler(tmp_path)

    def fail_open(_relative_path: str):
        raise MissingStorageTargetError()

    monkeypatch.setattr(handler, "open_rom_read", fail_open)
    assert (
        asyncio.run(handler.read_ps3_param_sfo(rom_fs_path="PS3", rom_fs_name="Game"))
        is None
    )


def test_stale_mapping_before_sfo_read_remains_a_typed_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    root_path = tmp_path / "library"
    platform_root = root_path / "PS3"
    platform_root.mkdir(parents=True)
    root = StorageRoot(
        id=31,
        name="PS3 revision fixture",
        container_path=str(root_path),
        active=True,
        mode="external_read_only",
    )
    mapping = PlatformStorageMapping(
        id=41,
        platform_id=10,
        storage_root_id=root.id,
        relative_path="PS3",
        version=7,
    )
    mapping.storage_root = root
    handler = FSRomsHandler.for_mapping(mapping)
    _write_sfo(platform_root / "Game (BCES01693)", _sfo_with_title_id("BCES01693"))

    class RevisionChangedRepository:
        def get_mapping(self, mapping_id: int):
            assert mapping_id == mapping.id
            mapping.version = 8
            return mapping

    context = MappingReadContext(
        mapping_id=mapping.id,
        expected_revision=7,
        repository=RevisionChangedRepository(),
    )
    monkeypatch.setattr(
        handler,
        "open_rom_read",
        lambda relative_path: context.open(StorageOperation.READ, relative_path),
    )

    with pytest.raises(StaleMappedReadError):
        asyncio.run(
            handler.read_ps3_param_sfo(
                rom_fs_path="PS3", rom_fs_name="Game (BCES01693)"
            )
        )
