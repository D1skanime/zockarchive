"""Publish a scanned track cover through its mapped read boundary."""

from pathlib import PurePosixPath

from utils.audio_tags import persist_embedded_cover


def publish_scan_soundtrack_cover(rom_file, rom, audio_path):
    from handler.database import db_rom_handler
    from handler.filesystem import fs_resource_handler, get_fs_rom_handler
    from handler.filesystem.scan_media_publication import ScanMediaBatch

    with ScanMediaBatch(rom.id, rom.platform_id, fs_resource_handler.storage) as unit:
        path = None
        if rom_file.track_meta.has_embedded_cover:
            handler = get_fs_rom_handler()
            source = PurePosixPath(audio_path)
            if handler._logical_root:
                source = source.relative_to(PurePosixPath(handler._logical_root))
            with handler.open_rom_read(source.as_posix()) as access:
                with access.binary_file() as source:
                    path = persist_embedded_cover(
                        source, rom.platform_id, rom.id, rom_file.id
                    )
            if path is None:
                return
        unit.publish_and_associate(
            lambda session: db_rom_handler.upsert_track_meta(
                rom_file.id, rom.id, {"cover_path": path}, session=session
            )
        )
