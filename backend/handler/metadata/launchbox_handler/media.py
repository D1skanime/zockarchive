from pathlib import Path
from typing import TYPE_CHECKING

from config.config_manager import MetadataMediaType
from handler.filesystem import fs_resource_handler
from handler.metadata.ss_handler import get_preferred_media_types
from utils.database import safe_str_to_bool

if TYPE_CHECKING:
    from models.rom import Rom

from .local_images import (
    _select_remote_cover,
)
from .local_images import get_cover as _get_cover
from .local_images import (
    get_images,
    get_screenshots,
    rom_region_shortcodes,
)
from .types import (
    LAUNCHBOX_MANUALS_DIR,
    LAUNCHBOX_VIDEOS_DIR,
    LaunchboxImage,
    LaunchboxMetadata,
    LaunchboxRom,
    MediaRequest,
)
from .utils import (
    coalesce,
    dedupe_words,
    file_uri_for_local_path,
    parse_list,
    parse_playmode,
    parse_release_date,
    parse_videourl,
    sanitize_filename,
)

__all__ = ("_get_cover", "_select_remote_cover")

RECOGNIZED_VIDEO_EXTENSIONS: tuple[str, ...] = (
    ".mp4",
    ".webm",
    ".avi",
    ".mkv",
    ".mov",
    ".wmv",
)


def local_media_req(
    *,
    platform_name: str | None,
    fs_name: str,
    local: dict[str, str] | None,
    remote: dict | None,
    remote_images: list[dict] | None,
    remote_enabled: bool,
) -> MediaRequest:
    title = ((local or {}).get("Title") or "").strip()
    region_hint = ((local or {}).get("Region") or "").strip() or None
    return MediaRequest(
        platform_name,
        fs_name,
        title,
        region_hint,
        remote_images,
        remote_enabled,
        rom_region_shortcodes(fs_name),
    )


def remote_media_req(
    *,
    remote: dict | None,
    remote_images: list[dict] | None,
    remote_enabled: bool,
    platform_name: str | None = None,
    fs_name: str = "",
) -> MediaRequest:
    title = ((remote or {}).get("Name") or "").strip()
    if not platform_name and remote:
        platform_name = (remote.get("Platform") or "").strip() or None
    return MediaRequest(
        platform_name,
        fs_name,
        title,
        None,
        remote_images,
        remote_enabled,
        rom_region_shortcodes(fs_name),
    )


def _build_local_media_context(
    req: MediaRequest, base_dir: Path
) -> tuple[Path, list[str]] | None:
    if not req.platform_name or not base_dir.exists():
        return None
    base = (base_dir / req.platform_name).resolve()
    if not base.is_dir():
        return None
    stems = list(
        dict.fromkeys(
            sanitize_filename(value)
            for value in (Path(req.fs_name).stem, req.title)
            if value and sanitize_filename(value)
        )
    )
    return (base, stems) if stems else None


def _get_manuals(req: MediaRequest) -> str | None:
    context = _build_local_media_context(req, LAUNCHBOX_MANUALS_DIR)
    if context is None:
        return None
    base, stems = context
    pdfs = sorted(
        (
            path
            for path in base.iterdir()
            if path.is_file() and path.suffix.lower() == ".pdf"
        ),
        key=lambda path: (len(path.name), path.name.lower()),
    )
    for allow_prefix in (False, True):
        for stem in stems:
            for path in pdfs:
                key = sanitize_filename(path.stem).lower()
                if (
                    key.startswith(stem.lower())
                    if allow_prefix
                    else key == stem.lower()
                ):
                    url = file_uri_for_local_path(path)
                    if url:
                        return url
    return None


def _get_video(req: MediaRequest) -> str | None:
    context = _build_local_media_context(req, LAUNCHBOX_VIDEOS_DIR)
    if context is None:
        return None
    base, stems = context
    for stem in stems:
        for ext in RECOGNIZED_VIDEO_EXTENSIONS:
            candidate = base / f"{stem}{ext}"
            if candidate.is_file():
                return file_uri_for_local_path(candidate)
    return None


def build_launchbox_metadata(
    *,
    local: dict[str, str] | None = None,
    remote: dict | None = None,
    images: list[LaunchboxImage],
) -> LaunchboxMetadata:
    local_release_date = local.get("ReleaseDate") if local else None
    remote_release_date = remote.get("ReleaseDate") if remote else None

    def parse_int(value: object) -> int:
        try:
            return int(value)  # type: ignore[call-overload]
        except (TypeError, ValueError):
            return 0

    def parse_float(value: object) -> float:
        try:
            return float(value)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return 0.0

    playmode = local.get("PlayMode") if local else None
    publisher = coalesce(
        local.get("Publisher") if local else None,
        remote.get("Publisher") if remote else None,
    )
    developer = coalesce(
        local.get("Developer") if local else None,
        remote.get("Developer") if remote else None,
    )
    return LaunchboxMetadata(
        {
            "first_release_date": parse_release_date(
                coalesce(local_release_date, remote_release_date)
            ),
            "max_players": parse_int(
                coalesce(
                    local.get("MaxPlayers") if local else None,
                    remote.get("MaxPlayers") if remote else None,
                )
            ),
            "release_type": coalesce(
                local.get("ReleaseType") if local else None,
                remote.get("ReleaseType") if remote else None,
            )
            or "",
            "cooperative": (
                parse_playmode(playmode)
                if playmode
                else safe_str_to_bool(
                    (remote.get("Cooperative") if remote else None) or "false"
                )
            ),
            "youtube_video_id": parse_videourl(
                coalesce(
                    local.get("VideoUrl") if local else None,
                    remote.get("VideoURL") if remote else None,
                )
            ),
            "community_rating": parse_float(
                coalesce(
                    local.get("CommunityStarRating") if local else None,
                    remote.get("CommunityRating") if remote else None,
                )
            ),
            "community_rating_count": parse_int(
                coalesce(
                    local.get("CommunityStarRatingTotalVotes") if local else None,
                    remote.get("CommunityRatingCount") if remote else None,
                )
            ),
            "wikipedia_url": coalesce(
                local.get("WikipediaURL") if local else None,
                remote.get("WikipediaURL") if remote else None,
            )
            or "",
            "esrb": (
                coalesce(
                    local.get("Rating") if local else None,
                    remote.get("ESRB") if remote else None,
                )
                or ""
            )
            .split(" - ")[0]
            .strip(),
            "genres": parse_list(
                coalesce(
                    local.get("Genre") if local else None,
                    remote.get("Genres") if remote else None,
                )
            ),
            "companies": dedupe_words([publisher, developer]),
            "images": images,
        }
    )


def populate_rom_specific_paths(
    metadata: LaunchboxMetadata, rom: "Rom"
) -> LaunchboxMetadata:
    if MetadataMediaType.VIDEO in get_preferred_media_types() and metadata.get(
        "video_url"
    ):
        base = fs_resource_handler.get_media_resources_path(
            rom.platform_id, rom.id, MetadataMediaType.VIDEO
        )
        ext = Path(metadata["video_url"]).suffix.lower()
        metadata["video_path"] = (
            f"{base}/video{ext if ext in RECOGNIZED_VIDEO_EXTENSIONS else '.mp4'}"
        )
    return metadata


def build_rom(
    *,
    local: dict[str, str] | None,
    remote: dict | None,
    launchbox_id: int | None,
    media_req: MediaRequest | None = None,
) -> LaunchboxRom:
    images = get_images(media_req) if media_req else []
    url_cover = _get_cover(media_req) if media_req else None
    screenshots = get_screenshots(media_req) if media_req else []
    manual = _get_manuals(media_req) if media_req else None
    video = _get_video(media_req) if media_req else None
    metadata = build_launchbox_metadata(local=local, remote=remote, images=images)
    if video:
        metadata["video_url"] = video
    return LaunchboxRom(
        launchbox_id=int(launchbox_id) if launchbox_id is not None else None,
        name=(
            coalesce(
                local.get("Title") if local else None,
                remote.get("Name") if remote else None,
            )
            or ""
        ).strip(),
        summary=(
            coalesce(
                local.get("Notes") if local else None,
                remote.get("Overview") if remote else None,
            )
            or ""
        ).strip(),
        url_cover=url_cover or "",
        url_screenshots=screenshots or [],
        url_manual=manual or "",
        launchbox_metadata=metadata,
    )
