"""Validation for parent-owned visual media before it reaches owned storage."""

import threading
from io import BytesIO

import magic
from PIL import Image, UnidentifiedImageError

from models.rom import RomOwnedMediaRole
from utils.media_types import ALLOWED_VIDEO_EXTENSIONS, MEDIA_MIME_OVERRIDES

_OWNED_MEDIA_LIMIT = 10 * 1024 * 1024
_MIME_DETECTOR = magic.Magic(mime=True)
_MIME_DETECTOR_LOCK = threading.Lock()
_IMAGE_MEDIA = {
    "GIF": ("image/gif", "gif"),
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}


def validate_owned_visual_media(
    role: RomOwnedMediaRole, content: bytes
) -> tuple[str, str]:
    """Return the trusted MIME and extension for an image or Hero-only WebM."""
    if not content or len(content) > _OWNED_MEDIA_LIMIT:
        raise ValueError("Owned media exceeds the 10 MiB limit")
    if role is RomOwnedMediaRole.HERO and _is_webm(content):
        return MEDIA_MIME_OVERRIDES[".webm"], "webm"
    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
            media = _IMAGE_MEDIA.get(image.format or "")
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError("Owned media must be a GIF, PNG, JPEG, or WebP image") from exc
    if media is None:
        raise ValueError("Owned media image type is not supported")
    return media


def _is_webm(content: bytes) -> bool:
    """Accept a WebM only when libmagic verifies the container MIME type."""
    if ".webm" not in ALLOWED_VIDEO_EXTENSIONS:
        return False
    try:
        with _MIME_DETECTOR_LOCK:
            detected_mime = _MIME_DETECTOR.from_buffer(content)
    except magic.MagicException:
        return False
    return detected_mime == MEDIA_MIME_OVERRIDES[".webm"]
