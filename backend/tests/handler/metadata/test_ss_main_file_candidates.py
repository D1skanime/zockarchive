"""Direct ScreenScraper main-file selection contracts for cartridge folders."""

from types import SimpleNamespace
from typing import cast

from handler.metadata.ss_main_file_candidates import select_ss_main_file_candidates
from models.rom import RomFile


def _file(
    *,
    path: str,
    name: str,
    extension: str,
    top_level: bool,
    hashes: tuple[str, str, str] = ("crc", "md5", "sha1"),
) -> SimpleNamespace:
    return SimpleNamespace(
        file_path=path,
        file_name=name,
        file_extension=extension,
        file_size_bytes=1024,
        is_top_level=top_level,
        crc_hash=hashes[0],
        md5_hash=hashes[1],
        sha1_hash=hashes[2],
    )


def test_game_boy_folder_uses_only_direct_cartridge_members():
    root = "GB GameBoy/EU - Version/Adventures of Lolo (Europe)-d1sk"
    files = cast(
        list[RomFile],
        [
            _file(
                path=root,
                name="Adventures of Lolo.gb",
                extension="gb",
                top_level=False,
            ),
            _file(
                path=root,
                name="manual.txt",
                extension="txt",
                top_level=False,
            ),
            _file(
                path=f"{root}/extras",
                name="sound.gb",
                extension="gb",
                top_level=False,
            ),
        ],
    )

    candidates = select_ss_main_file_candidates(
        files, platform_slug="gb", game_root=root
    )

    assert [(item.relative_path, item.is_folder_cartridge) for item in candidates] == [
        ("Adventures of Lolo.gb", True)
    ]


def test_direct_game_boy_archive_remains_eligible_for_screenscraper():
    archive = _file(
        path="",
        name="Pokemon Yellow (Europe).zip",
        extension="zip",
        top_level=True,
    )

    candidates = select_ss_main_file_candidates(
        cast(list[RomFile], [archive]), platform_slug="gb", game_root=archive.file_name
    )

    assert [(item.relative_path, item.is_direct_game_file) for item in candidates] == [
        ("Pokemon Yellow (Europe).zip", True)
    ]
