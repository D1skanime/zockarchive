"""LaunchBox image discovery for local mirrors and remote catalog records."""

from pathlib import Path

from config.config_manager import config_manager as cm
from handler.filesystem import fs_rom_handler
from handler.filesystem.base_handler import region_name_to_provider_shortcode

from .types import LAUNCHBOX_IMAGES_DIR, LaunchboxImage, LocalMediaContext, MediaRequest
from .utils import (
    file_uri_for_local_path,
    launchbox_region_to_shortcode,
    sanitize_filename,
)

COVER_PRIORITY_TYPES: tuple[str, ...] = (
    "Box - Front",
    "Box - Front - Reconstructed",
    "Fanart - Box - Front",
    "Box - 3D",
    "Amazon Poster",
    "Epic Games Poster",
    "GOG Poster",
    "Steam Poster",
)

LOCAL_IMAGE_CATEGORIES: tuple[str, ...] = (
    "Advertisement Flyer - Back",
    "Advertisement Flyer - Front",
    "Box - Back",
    "Box - Back - Reconstructed",
    "Box - Full",
    "Box - Spine",
    "Cart - Front",
    "Cart - 3D",
    "Banner",
    "Clear Logo",
    "Fanart - Box - Back",
    "Fanart - Background",
    "Amazon Background",
    "Epic Games Background",
    "Origin Background",
    "Uplay Background",
)


def rom_region_shortcodes(fs_name: str) -> tuple[str, ...]:
    """Return provider region shortcodes ordered for a ROM filename."""
    if not fs_name:
        return ()

    priority = cm.get_config().SCAN_REGION_PRIORITY
    rom_codes: list[str] = []
    for region_name in fs_rom_handler.parse_tags(fs_name).regions:
        code = region_name_to_provider_shortcode(region_name)
        if code and code not in rom_codes:
            rom_codes.append(code)
    rom_codes.sort(
        key=lambda code: priority.index(code) if code in priority else len(priority)
    )
    return tuple(dict.fromkeys(rom_codes + priority)) if rom_codes else ()


def _build_context(req: MediaRequest) -> LocalMediaContext | None:
    if not req.platform_name or not LAUNCHBOX_IMAGES_DIR.exists():
        return None
    base = (LAUNCHBOX_IMAGES_DIR / req.platform_name).resolve()
    if not base.is_dir():
        return None

    stems: list[str] = []
    for value in (Path(req.fs_name).stem if req.fs_name else "", req.title):
        clean = sanitize_filename(value)
        if clean and clean not in stems:
            stems.append(clean)
    if not stems:
        return None

    preferred_regions: list[str] = []
    if req.region_hint:
        preferred_regions.extend(
            part.strip() for part in req.region_hint.split(",") if part.strip()
        )
    return {"base": base, "stems": stems, "preferred_regions": preferred_regions}


def _find_candidates(
    ctx: LocalMediaContext,
    category_name: str,
    *,
    indexed_preference: tuple[int, ...] | None = None,
    indexed_only_preferred: bool = False,
) -> tuple[list[Path], str]:
    category_dir = ctx["base"] / category_name
    if not category_dir.is_dir():
        return [], ""

    search_dirs: list[Path] = []
    for region in ctx["preferred_regions"]:
        path = category_dir / region
        if path.is_dir() and path not in search_dirs:
            search_dirs.append(path)
    search_dirs.extend(
        path
        for path in sorted(category_dir.iterdir(), key=lambda path: path.name.lower())
        if path.is_dir() and path not in search_dirs
    )
    if category_dir not in search_dirs:
        search_dirs.append(category_dir)

    for directory in search_dirs:
        for stem in ctx["stems"]:
            plain: Path | None = None
            indexed: list[tuple[int, Path]] = []
            try:
                for path in directory.iterdir():
                    if not (
                        path.is_file()
                        and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
                    ):
                        continue
                    if path.stem == stem:
                        plain = path
                    elif (
                        path.stem.startswith(f"{stem}-")
                        and path.stem[len(stem) + 1 :].isdigit()
                    ):
                        indexed.append((int(path.stem[len(stem) + 1 :]), path))
            except (OSError, PermissionError):
                continue
            if not indexed and plain is None:
                continue
            indexed.sort(key=lambda item: (item[0], item[1].name.lower()))
            if indexed_preference:
                by_number = dict(indexed)
                preferred = [
                    by_number[number]
                    for number in indexed_preference
                    if number in by_number
                ]
                if preferred:
                    return preferred, (
                        "" if directory == category_dir else directory.name
                    )
                if indexed_only_preferred:
                    return ([plain] if plain else []), (
                        "" if directory == category_dir else directory.name
                    )
            candidates = [path for _, path in indexed] or ([plain] if plain else [])
            return candidates, "" if directory == category_dir else directory.name
    return [], ""


def _select_remote_cover(
    remote_images: list[dict], region_shortcodes: tuple[str, ...]
) -> dict | None:
    for image_type in COVER_PRIORITY_TYPES:
        typed = [
            image
            for image in remote_images
            if image.get("Type") == image_type and image.get("FileName")
        ]
        if not typed:
            continue
        for code in region_shortcodes:
            match = next(
                (
                    image
                    for image in typed
                    if launchbox_region_to_shortcode(image.get("Region")) == code
                ),
                None,
            )
            if match:
                return match
        return typed[0]
    return None


def get_cover(req: MediaRequest) -> str | None:
    cover: str | None = None
    if req.remote_enabled and req.remote_images:
        selected = _select_remote_cover(req.remote_images, req.region_shortcodes)
        if selected:
            cover = f"https://images.launchbox-app.com/{selected['FileName']}"
    ctx = _build_context(req)
    if ctx:
        for category in COVER_PRIORITY_TYPES:
            candidates, _ = _find_candidates(
                ctx, category, indexed_preference=(1,), indexed_only_preferred=True
            )
            if candidates:
                local_url = file_uri_for_local_path(candidates[0])
                if local_url:
                    return local_url
    return cover


def get_screenshots(req: MediaRequest) -> list[str]:
    screenshots = [
        f"https://images.launchbox-app.com/{image['FileName']}"
        for image in req.remote_images or []
        if req.remote_enabled
        and image.get("FileName")
        and "Screenshot" in image.get("Type", "")
    ]
    ctx = _build_context(req)
    if not ctx:
        return screenshots
    local_screens: list[str] = []
    for category in (
        "Amazon Screenshot",
        "Epic Games Screenshot",
        "GOG Screenshot",
        "Origin Screenshot",
        "Screenshot - Game Title",
        "Screenshot - Game Select",
        "Screenshot - Gameplay",
        "Screenshot - High Scores",
        "Screenshot - Game Over",
        "Steam Screenshot",
    ):
        candidates, _ = _find_candidates(ctx, category)
        for path in candidates:
            url = file_uri_for_local_path(path)
            if url and url not in local_screens:
                local_screens.append(url)
    return local_screens or screenshots


def get_images(req: MediaRequest) -> list[LaunchboxImage]:
    images = [
        LaunchboxImage(
            {
                "url": f"https://images.launchbox-app.com/{image['FileName']}",
                "type": image.get("Type", ""),
                "region": image.get("Region", ""),
            }
        )
        for image in req.remote_images or []
        if req.remote_enabled and image.get("FileName")
    ]
    ctx = _build_context(req)
    if ctx:
        local_images: list[LaunchboxImage] = []
        for category in LOCAL_IMAGE_CATEGORIES:
            candidates, region = _find_candidates(ctx, category)
            for path in candidates:
                url = file_uri_for_local_path(path)
                if url:
                    local_images.append(
                        LaunchboxImage({"url": url, "type": category, "region": region})
                    )
        if local_images:
            images = local_images
    return list({image["url"]: image for image in images}.values())
