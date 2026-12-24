"""Enums, constants and standalone value objects shared across the ROM package.

None of these types hold a relationship to another ROM-family model, so they
carry no import-order constraint and are safe to import from any sibling
module in this package.
"""

from __future__ import annotations

import enum
import hashlib
import re
from typing import TypedDict

from sqlalchemy import Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from models.base import BaseModel
from utils.filesystem import sanitize_filename

# Max length of the precomputed natural-sort key column.
NAME_SORT_KEY_MAX_LENGTH = 500
INCARNATION_TOKEN_LENGTH = 32
# Max length for free-text audio tag columns (title/artist/album).
AUDIO_TAG_MAX_LENGTH = 512
PC_COMPONENT_PATH_MAX_LENGTH = 700
OWNED_MEDIA_PATH_MAX_LENGTH = 700
OWNED_MEDIA_PROVIDER_ID_MAX_LENGTH = 450
OWNED_MEDIA_DISPLAY_LABEL_MAX_LENGTH = 255
ARTICLE_PREFIX_RE = re.compile(r"^(the|a|an)\s+")
DIGIT_RUN_RE = re.compile(r"\d+")


def compute_name_sort_key(name: str | None) -> str:
    """Precompute the natural-sort key stored in `Rom.name_sort_key`"""
    value = (name or "").lower()
    value = ARTICLE_PREFIX_RE.sub("", value).strip()
    value = DIGIT_RUN_RE.sub(lambda m: m.group(0).zfill(12), value)
    return value[:NAME_SORT_KEY_MAX_LENGTH]


class RomFileCategory(enum.StrEnum):
    GAME = "game"
    DLC = "dlc"
    HACK = "hack"
    MANUAL = "manual"
    PATCH = "patch"
    UPDATE = "update"
    MOD = "mod"
    DEMO = "demo"
    TRANSLATION = "translation"
    PROTOTYPE = "prototype"
    CHEAT = "cheat"
    SOUNDTRACK = "soundtrack"
    SCREENSHOT = "screenshot"


class RomComponentKind(enum.StrEnum):
    BASE = "base"
    UPDATE = "update"
    DLC = "dlc"
    HOTFIX = "hotfix"
    LANGUAGE_PACK = "language_pack"
    EXTRA = "extra"
    UNRESOLVED = "unresolved"
    FOLDER = "folder"


class DownloadCategory(enum.StrEnum):
    """Operator-facing download groups for one persisted manifest member."""

    MAIN_GAME = "main_game"
    UPDATES_PATCHES = "updates_patches"
    DLCS = "dlcs"
    EXPANSIONS = "expansions"
    SOUNDTRACK = "soundtrack"
    MANUAL = "manual"
    ARTBOOK_EXTRAS = "artbook_extras"
    UNASSIGNED = "unassigned"


class DownloadMemberClassification(enum.StrEnum):
    """Structural file facts used to explain browser download suitability."""

    MAIN_GAME = "main_game"
    INSTALLER = "installer"
    ARCHIVE = "archive"
    UNASSIGNED = "unassigned"


class DownloadReadiness(enum.StrEnum):
    """Whether a complete component can be represented by browser file handoffs."""

    UNKNOWN = "unknown"
    BROWSER_READY = "browser_ready"
    STRUCTURE_BOUND = "structure_bound"


class RomComponentLocalMediaRole(enum.StrEnum):
    COVER = "cover"
    BACKGROUND = "background"
    GALLERY = "gallery"


class RomComponentOwnedMediaRole(enum.StrEnum):
    COVER = "cover"
    BACKGROUND = "background"
    GALLERY = "gallery"
    SCREENSHOT = "screenshot"
    ARTWORK = "artwork"
    SOUNDTRACK = "soundtrack"
    VIDEO = "video"


class RomComponentOwnedMediaOrigin(enum.StrEnum):
    UPLOAD = "upload"
    PROVIDER = "provider"


def derive_pc_component_provider_media_id(
    provider: str, role: RomComponentOwnedMediaRole, content_sha256: str
) -> str:
    """Return a stable provider identity derived only from validated content."""
    payload = f"pc-component-provider-media:v1:{provider}:{role.value}:{content_sha256}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class RomOwnedMediaOrigin(enum.StrEnum):
    UPLOAD = "upload"
    PROVIDER = "provider"


class RomOwnedMediaRole(enum.StrEnum):
    COVER = "cover"
    SCREENSHOT = "screenshot"
    ARTWORK = "artwork"
    LOGO = "logo"
    HERO = "hero"
    SOUNDTRACK = "soundtrack"


class RomOwnedMediaState(enum.StrEnum):
    ACTIVE = "active"
    TOMBSTONED = "tombstoned"


class RomOwnedMediaSurface(enum.StrEnum):
    OVERVIEW = "overview"
    BACKGROUND = "background"
    SOUNDTRACK = "soundtrack"


class RomOwnedMediaSelectionRole(enum.StrEnum):
    """Independent display decisions that can be initialized once per ROM."""

    HERO = "hero"
    LOGO = "logo"
    SCREENSHOTS = "screenshots"
    BACKGROUNDS = "backgrounds"


class RomOwnedMediaSelectionOrigin(enum.StrEnum):
    """Whether an initialized display decision came from policy or an editor."""

    AUTOMATIC_PENDING = "automatic_pending"
    AUTOMATIC = "automatic"
    MANUAL = "manual"


def derive_owned_media_display_label(
    filename: str, *, reject_unsafe_input: bool = False
) -> str:
    """Return a bounded, filename-only label for owned media intake."""
    if not isinstance(filename, str) or any(ord(char) < 32 for char in filename):
        raise ValueError("display label must not contain control characters")
    if reject_unsafe_input and (
        "/" in filename
        or "\\" in filename
        or "://" in filename
        or filename.startswith(("/", "\\"))
    ):
        raise ValueError("display label must be a filename, not a path or URL")
    filename = filename.replace("\\", "/")
    return sanitize_filename(filename)[:OWNED_MEDIA_DISPLAY_LABEL_MAX_LENGTH]


def validate_owned_media_display_label(label: str) -> str:
    """Reject catalog labels that are not already safe filename-only values."""
    if (
        not isinstance(label, str)
        or not label
        or len(label) > OWNED_MEDIA_DISPLAY_LABEL_MAX_LENGTH
        or any(ord(char) < 32 for char in label)
        or "/" in label
        or "\\" in label
        or "://" in label
    ):
        raise ValueError("display label must be a bounded filename-only value")
    return label


class RomUserStatus(enum.StrEnum):
    INCOMPLETE = "incomplete"  # Started but not finished
    FINISHED = "finished"  # Reached the end of the game
    COMPLETED_100 = "completed_100"  # Completed 100%
    RETIRED = "retired"  # Won't play again
    NEVER_PLAYING = "never_playing"  # Will never play


class SiblingRom(BaseModel):
    __tablename__ = "sibling_roms"

    rom_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sibling_rom_id: Mapped[int] = mapped_column(Integer, primary_key=True)

    __table_args__ = (
        UniqueConstraint("rom_id", "sibling_rom_id", name="unique_sibling_roms"),
    )


class RomArchiveMember(TypedDict):
    name: str
    size: int
    crc_hash: str
    md5_hash: str
    sha1_hash: str
