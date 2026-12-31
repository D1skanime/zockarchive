"""Scanned soundtrack paths remain relative to the active mapping."""

from contextlib import nullcontext
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from utils.scan_audio_cover import publish_scan_soundtrack_cover


@pytest.mark.parametrize(
    "root,path,expected",
    [
        ("GB GameBoy", "GB GameBoy/Folder/track.flac", "Folder/track.flac"),
        ("GB GameBoy/Folder", "GB GameBoy/Folder/track.flac", "track.flac"),
        ("", "Folder/track.flac", "Folder/track.flac"),
    ],
)
def test_cover_uses_bound_root_relative_source(monkeypatch, root, path, expected):
    import handler.filesystem as filesystem
    import handler.filesystem.scan_media_publication as publication
    import utils.scan_audio_cover as cover

    access = SimpleNamespace(binary_file=lambda: nullcontext(BytesIO(b"audio")))
    handler = SimpleNamespace(
        _logical_root=root, open_rom_read=MagicMock(return_value=nullcontext(access))
    )
    unit = SimpleNamespace(publish_and_associate=MagicMock())
    monkeypatch.setattr(filesystem, "get_fs_rom_handler", lambda: handler)
    monkeypatch.setattr(publication, "ScanMediaBatch", lambda *args: nullcontext(unit))
    monkeypatch.setattr(cover, "persist_embedded_cover", lambda *args: "cover.png")
    track = SimpleNamespace(id=3, track_meta=SimpleNamespace(has_embedded_cover=True))
    publish_scan_soundtrack_cover(track, SimpleNamespace(id=2, platform_id=1), path)
    handler.open_rom_read.assert_called_once_with(expected)
    unit.publish_and_associate.assert_called_once()


def test_cover_rejects_a_source_outside_bound_root(monkeypatch):
    import handler.filesystem as filesystem
    import handler.filesystem.scan_media_publication as publication

    handler = SimpleNamespace(_logical_root="GB GameBoy/DE", open_rom_read=MagicMock())
    monkeypatch.setattr(filesystem, "get_fs_rom_handler", lambda: handler)
    monkeypatch.setattr(
        publication, "ScanMediaBatch", lambda *args: nullcontext(SimpleNamespace())
    )
    track = SimpleNamespace(id=3, track_meta=SimpleNamespace(has_embedded_cover=True))
    with pytest.raises(ValueError):
        publish_scan_soundtrack_cover(
            track, SimpleNamespace(id=2, platform_id=1), "GB GameBoy/Japan/track.flac"
        )
    handler.open_rom_read.assert_not_called()
