from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from endpoints import roms as rom_endpoints
from endpoints.roms import content as rom_content
from endpoints.roms import lookup as rom_lookup
from handler.filesystem.base_handler import ExternalFSHandler
from handler.filesystem.firmware_handler import FSFirmwareHandler
from handler.filesystem.storage_composition import (
    StorageCompositionConfig,
    build_storage_composition,
)
from handler.filesystem.storage_policy import OwnedStorageKind, StorageOperation


def _composition(root: Path):
    owned = {kind: root.parent / kind.value for kind in OwnedStorageKind}
    return build_storage_composition(StorageCompositionConfig(root, owned))


def test_external_handler_binds_caller_paths_to_composition_descriptor(
    tmp_path: Path,
) -> None:
    root = tmp_path / "library"
    root.mkdir()
    descriptor = _composition(root).legacy_external
    handler = ExternalFSHandler(root, descriptor)
    access = handler.open_access(StorageOperation.LIST, "")
    try:
        assert access._descriptor is not None
        assert handler.storage is descriptor
    finally:
        access.close()


def test_external_handler_rejects_path_descriptor_mismatch(tmp_path: Path) -> None:
    root = tmp_path / "library"
    root.mkdir()
    descriptor = _composition(root).legacy_external
    with pytest.raises(ValueError):
        ExternalFSHandler(tmp_path / "caller-controlled", descriptor)


@pytest.mark.asyncio
async def test_firmware_hashes_use_read_capability(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "library"
    root.mkdir()
    descriptor = _composition(root).legacy_external
    handler = FSFirmwareHandler(descriptor)
    calls = []

    class Read:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return b"firmware"

    def open_access(operation, path):
        calls.append((operation, path))
        return Read()

    monkeypatch.setattr(handler, "open_access", open_access)
    hashes = await handler.calculate_file_hashes("bios", "firmware.bin")
    assert calls == [(StorageOperation.READ, "bios/firmware.bin")]
    assert set(hashes) == {"crc_hash", "md5_hash", "sha1_hash"}


def test_enumeration_and_scan_modules_declare_exact_capabilities() -> None:
    expected = {
        "backend/handler/scan_mapping_execution.py": "SCAN",
        "backend/endpoints/sockets/scan_platform_execution.py": "SCAN",
        "backend/endpoints/heartbeat.py": "LIST",
        "backend/config/config_manager.py": "LIST",
    }
    repo = Path(__file__).parents[4]
    for relative, operation in expected.items():
        tree = ast.parse((repo / relative).read_text())
        attributes = {
            node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)
        }
        assert operation in attributes, f"{relative} lacks {operation} capability"

    watcher_source = (repo / "backend/watcher.py").read_text()
    assert "MappedScanCommand" in watcher_source
    assert "mapping_id" in watcher_source
    assert "expected_revision" in watcher_source


@pytest.mark.parametrize(
    ("relative", "operation"),
    [
        ("backend/handler/filesystem/roms_handler.py", "READ"),
        ("backend/endpoints/streaming.py", "STREAM"),
        ("backend/endpoints/roms/files.py", "DOWNLOAD"),
        pytest.param(
            "backend/endpoints/roms/__init__.py",
            "DOWNLOAD",
            id="backend/endpoints/roms/__init__.py-DOWNLOAD",
        ),
    ],
)
def test_rom_consumers_declare_exact_capabilities(
    relative: str, operation: str
) -> None:
    repo = Path(__file__).parents[4]
    if relative == "backend/endpoints/roms/__init__.py":
        assert rom_endpoints._deliver_rom_content is rom_content._deliver_rom_content
        assert rom_endpoints.download_roms is rom_lookup.download_roms
        assert "preflight_mapped_download(" in inspect.getsource(
            rom_content._deliver_rom_content
        )
        assert "preflight_mapped_downloads(" in inspect.getsource(
            rom_lookup.download_roms
        )
        helper_sources = (repo / "backend/endpoints/roms/files.py").read_text() + (
            repo / "backend/endpoints/roms/base.py"
        ).read_text()
        assert "MappingReadContext" in helper_sources
        assert "StorageOperation.DOWNLOAD" in helper_sources
        return

    source = (repo / relative).read_text()
    tree = ast.parse(source)
    attributes = {
        node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)
    }
    assert operation in attributes
    assert "MappingReadContext" in source


def test_rom_download_routes_delegate_to_the_capability_preflight() -> None:
    repo = Path(__file__).parents[4]
    content_source = (repo / "backend/endpoints/roms/content.py").read_text()
    lookup_source = (repo / "backend/endpoints/roms/lookup.py").read_text()

    assert "preflight_mapped_download" in content_source
    assert "preflight_mapped_downloads" in lookup_source


def test_external_downloads_do_not_construct_path_responses() -> None:
    repo = Path(__file__).parents[4]
    files_source = (repo / "backend/endpoints/roms/files.py").read_text()
    assert "MappedContentResponse" in files_source
    assert "preflight_mapped_download" in files_source
