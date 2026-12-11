import re
from pathlib import Path, PureWindowsPath

from defusedxml import ElementTree as ET

from logger.logger import log
from utils.provider_diagnostics import (
    MalformedProviderResponse,
    ProviderUnavailable,
    report_provider_fault,
)

from .platforms import get_platform
from .types import LAUNCHBOX_PLATFORMS_DIR


class LocalSource:
    def __init__(self) -> None:
        self._cache: dict[str, dict[str, dict[str, str]]] = {}
        self._mtime: dict[str, int] = {}

    async def get_rom(self, fs_name: str, platform_slug: str) -> dict[str, str] | None:
        matches = await self.get_matched_roms(fs_name, platform_slug)
        return matches[0] if matches else None

    async def get_rom_by_id(
        self, database_id: int, platform_slug: str
    ) -> dict[str, str] | None:
        """Resolve a local LaunchBox database ID without relying on cloud metadata."""
        # An empty query refreshes the XML-backed cache without admitting a title
        # match. Confirmed local IDs must survive filenames with spelling errors.
        await self.get_matched_roms("", platform_slug)
        for entry in self._cache.get(platform_slug, {}).values():
            if entry.get("DatabaseID") == str(database_id):
                return entry
        return None

    async def get_matched_roms(
        self, search_term: str, platform_slug: str
    ) -> list[dict[str, str]]:
        """Return bounded local-title candidates for the normal manual search.

        A scan still calls :meth:`get_rom` and receives the best exact local
        entry.  The manual-match dialog, however, needs the comparable nearby
        entries so an operator can see why a learned ranking does or does not
        prefer one candidate.
        """
        if not LAUNCHBOX_PLATFORMS_DIR.exists():
            return []

        platform_name = get_platform(platform_slug).get("name")
        xml_path = (
            LAUNCHBOX_PLATFORMS_DIR / f"{platform_name}.xml" if platform_name else None
        )
        if not xml_path or not xml_path.exists():
            return []

        current_mtime = xml_path.stat().st_mtime_ns
        if (
            platform_slug not in self._cache
            or self._mtime.get(platform_slug) != current_mtime
        ):
            try:
                indexed_val: dict[str, dict[str, str]] = {}
                root = ET.parse(str(xml_path.resolve())).getroot()
                if root is not None:
                    for game_elem in root.findall(".//Game"):
                        entry: dict[str, str] = {}
                        for child_elem in game_elem:
                            if child_elem.tag and child_elem.text is not None:
                                entry[child_elem.tag] = child_elem.text
                        if not entry:
                            continue

                        app_path = (entry.get("ApplicationPath") or "").strip()
                        if app_path:
                            app_base = PureWindowsPath(app_path).name.strip().lower()
                            if app_base:
                                indexed_val.setdefault(app_base, entry)

                        title = (entry.get("Title") or "").strip().lower()
                        if title:
                            indexed_val.setdefault(f"title:{title}", entry)
            except (ET.ParseError, FileNotFoundError, PermissionError) as e:
                report_provider_fault(
                    MalformedProviderResponse()
                    if isinstance(e, ET.ParseError)
                    else ProviderUnavailable()
                )
                log.warning(f"Failed to parse local LaunchBox XML {xml_path}: {e}")
                self._cache[platform_slug] = {}
                self._mtime[platform_slug] = current_mtime
                return []

            self._cache[platform_slug] = indexed_val
            self._mtime[platform_slug] = current_mtime

        indexed_val = self._cache[platform_slug]

        if not indexed_val:
            return []

        fs_key = search_term.strip().lower()
        if not fs_key:
            return []

        matches: list[dict[str, str]] = []

        def add(entry: dict[str, str] | None) -> None:
            if entry is not None and entry not in matches:
                matches.append(entry)

        direct = indexed_val.get(fs_key)
        add(direct)

        try:
            stem = Path(search_term).stem.strip().lower()
        except Exception:
            stem = ""

        if stem:
            add(indexed_val.get(f"title:{stem}"))

        add(indexed_val.get(f"title:{fs_key}"))

        query_tokens = " ".join(re.findall(r"[a-z0-9]+", stem or fs_key))
        if query_tokens:
            unique_entries = {id(entry): entry for entry in indexed_val.values()}
            for entry in unique_entries.values():
                title = (entry.get("Title") or "").strip().lower()
                title_tokens = " ".join(re.findall(r"[a-z0-9]+", title))
                if title_tokens.startswith(query_tokens):
                    add(entry)
                if len(matches) >= 25:
                    break

        return matches
