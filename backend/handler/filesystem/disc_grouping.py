"""Conservative multi-disc grouping for flat Dreamcast archive releases."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from handler.metadata.base_handler import UniversalPlatformSlug as UPS

_DISC_NAME = re.compile(
    r"^(?P<base>.+?)\s*\(Disc\s*(?P<disc>[1-9]\d*)\)" r"(?:\s*\(Track\s*\d+\))?$",
    re.IGNORECASE,
)


def group_dreamcast_disc_archives(
    platform_slug: str, candidates: list[str]
) -> list[dict]:
    """Group only complete, same-format Disc 1..N archive sets.

    The first disc remains the physical catalog path. This avoids treating a
    display title as a source path, while each grouped source becomes a normal
    selectable `RomFile` under that one catalog entry.
    """
    if platform_slug != UPS.DC:
        return [{"fs_name": name, "flat": True, "nested": False} for name in candidates]

    groups: dict[tuple[str, str], list[tuple[int, str]]] = defaultdict(list)
    singles: list[str] = []
    for name in candidates:
        path = Path(name)
        match = _DISC_NAME.match(path.stem)
        if match is None or path.suffix.lower() not in {".zip", ".7z", ".rar"}:
            singles.append(name)
            continue
        groups[(match.group("base").casefold(), path.suffix.casefold())].append(
            (int(match.group("disc")), name)
        )

    grouped: list[dict] = [
        {"fs_name": name, "flat": True, "nested": False} for name in singles
    ]
    for members in groups.values():
        ordered = sorted(members)
        discs = [disc for disc, _name in ordered]
        if len(ordered) < 2 or discs != list(range(1, len(ordered) + 1)):
            grouped.extend(
                {"fs_name": name, "flat": True, "nested": False}
                for _disc, name in ordered
            )
            continue
        sources = [name for _disc, name in ordered]
        grouped.append(
            {
                "fs_name": sources[0],
                "flat": True,
                "nested": False,
                "grouped_source_files": sources,
            }
        )
    return sorted(grouped, key=lambda rom: rom["fs_name"])
