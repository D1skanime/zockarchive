from handler.filesystem.disc_grouping import group_dreamcast_disc_archives
from handler.metadata.base_handler import UniversalPlatformSlug as UPS


def test_complete_dreamcast_disc_archives_become_one_canonical_source_group():
    disc_one = "Resident Evil - Code - Veronica (Germany) (Disc1) (Track1).zip"
    disc_two = "Resident Evil - Code - Veronica (Germany) (Disc2).zip"

    grouped = group_dreamcast_disc_archives(UPS.DC, [disc_two, disc_one])

    assert grouped == [
        {
            "fs_name": disc_one,
            "flat": True,
            "nested": False,
            "grouped_source_files": [disc_one, disc_two],
        }
    ]


def test_incomplete_or_different_region_disc_sets_remain_separate():
    candidates = [
        "Resident Evil - Code - Veronica (Germany) (Disc1).zip",
        "Resident Evil - Code - Veronica (USA) (Disc2).zip",
        "Resident Evil - Code - Veronica (Germany) (Disc3).zip",
    ]

    grouped = group_dreamcast_disc_archives(UPS.DC, candidates)

    assert [entry["fs_name"] for entry in grouped] == sorted(candidates)
    assert all("grouped_source_files" not in entry for entry in grouped)
