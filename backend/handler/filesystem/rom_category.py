"""Pure ROM file-category matching shared by scan and inventory code."""

from models.rom import RomFileCategory


def category_matches(category: str, path_parts: list[str]) -> bool:
    """Return whether normalized path parts select a ROM file category."""
    aliases = {category, f"{category}s"}
    if category == RomFileCategory.SOUNDTRACK:
        aliases.add("ost")
    return bool(aliases.intersection(path_parts))
