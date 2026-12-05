"""Derived properties, validators and the identity constructor for `Rom`.

Split out of `_aggregate.py` to keep that module's persistence definition
within the repository's size target. `RomPropertiesMixin` is a plain class
with no table of its own; SQLAlchemy resolves `@validates`/`@declared_attr`
members from anywhere in a mapped class's MRO, and the `@property`/
`@cached_property` methods below only touch `self` at call time, so mixing
this into `Rom` (`class Rom(RomPropertiesMixin, BaseModel)`) is equivalent
to defining these members directly on `Rom`.
"""

from __future__ import annotations

import copy
from datetime import datetime
from functools import cached_property
from typing import TYPE_CHECKING, Any

from sqlalchemy import and_, select
from sqlalchemy.orm import Mapped, column_property, declared_attr, validates

from config import FRONTEND_RESOURCES_PATH
from models.base import compute_file_name_parts
from models.rom._file import RomFile
from models.rom._shared import RomFileCategory, compute_name_sort_key

if TYPE_CHECKING:
    from models.platform import Platform
    from models.rom._file import RomLocalBackgroundAudio
    from models.rom._owned_media import RomOwnedBackgroundAudio


class RomPropertiesMixin:
    """Mixed into `Rom`; the annotations below describe columns and
    relationships that `Rom` actually defines (in `_aggregate.py`), purely
    so mypy can type-check these methods without seeing the full class.
    """

    if TYPE_CHECKING:
        id: Mapped[int]
        name: Mapped[str | None]
        name_sort_key: Mapped[str | None]
        fs_name: Mapped[str]
        fs_path: Mapped[str]
        path_manual: Mapped[str | None]
        path_screenshots: Mapped[list[str] | None]
        path_cover_s: Mapped[str | None]
        path_cover_l: Mapped[str | None]
        platform_id: Mapped[int]
        platform: Mapped[Platform]
        files: Mapped[list[RomFile]]
        local_background_audio: Mapped[list[RomLocalBackgroundAudio]]
        owned_background_audio: Mapped[list[RomOwnedBackgroundAudio]]
        igdb_id: Mapped[int | None]
        moby_id: Mapped[int | None]
        ss_id: Mapped[int | None]
        ra_id: Mapped[int | None]
        launchbox_id: Mapped[int | None]
        hasheous_id: Mapped[int | None]
        flashpoint_id: Mapped[str | None]
        hltb_id: Mapped[int | None]
        gamelist_id: Mapped[str | None]
        libretro_id: Mapped[str | None]
        igdb_metadata: Mapped[dict[str, Any] | None]
        moby_metadata: Mapped[dict[str, Any] | None]
        ss_metadata: Mapped[dict[str, Any] | None]
        ra_metadata: Mapped[dict[str, Any] | None]
        launchbox_metadata: Mapped[dict[str, Any] | None]
        gamelist_metadata: Mapped[dict[str, Any] | None]
        libretro_metadata: Mapped[dict[str, Any] | None]
        updated_at: Mapped[datetime]

        # Defined out-of-line on Rom via column_property, in _aggregate.py
        multi_file: Mapped[bool]
        top_level_file_count: Mapped[int]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._is_identifying = False

    @validates("name", "name_sort_key")
    def _sync_name_sort_key(self, key: str, value: str | None) -> str | None:
        """Keep the indexed `name_sort_key` in sync with `name`"""
        if key == "name_sort_key":
            return compute_name_sort_key(value or self.name)

        if self.name_sort_key is None or self.name_sort_key == compute_name_sort_key(
            self.name
        ):
            self.name_sort_key = compute_name_sort_key(value)

        return value

    @validates("fs_name")
    def _sync_fs_name_parts(self, _key: str, fs_name: str) -> str:
        """Derive the stored `fs_name_no_tags` / `fs_name_no_ext` /
        `fs_extension` columns whenever `fs_name` is assigned.

        Fires on attribute set (ORM construction and mutation) only. Bulk
        `update()` statements bypass the ORM and set these explicitly (see
        `update_rom`).
        """
        parts = compute_file_name_parts(fs_name)
        self.fs_name_no_tags = parts.no_tags
        self.fs_name_no_ext = parts.no_ext
        self.fs_extension = parts.extension
        return fs_name

    @property
    def platform_slug(self) -> str:
        return self.platform.slug

    @property
    def platform_fs_slug(self) -> str:
        return self.platform.fs_slug

    @property
    def platform_custom_name(self) -> str | None:
        return self.platform.custom_name

    @property
    def platform_display_name(self) -> str:
        return self.platform.custom_name or self.platform.name

    @cached_property
    def full_path(self) -> str:
        return f"{self.fs_path}/{self.fs_name}"

    @cached_property
    def has_manual(self) -> bool:
        return bool(self.path_manual)

    @declared_attr
    def has_soundtrack(cls) -> Mapped[bool]:
        return column_property(
            select(RomFile.id)
            .where(
                and_(
                    RomFile.rom_id == cls.id,
                    RomFile.category == RomFileCategory.SOUNDTRACK,
                )
            )
            .correlate_except(RomFile)
            .exists()
            .select()
            .scalar_subquery(),
            deferred=True,
        )

    @property
    def local_background_audio_file_ids(self) -> list[int]:
        return [selection.rom_file_id for selection in self.local_background_audio]

    @property
    def owned_background_audio_media_ids(self) -> list[int]:
        return [selection.media_id for selection in self.owned_background_audio]

    @cached_property
    def merged_screenshots(self) -> list[str]:
        if self.path_screenshots:
            return [f"{FRONTEND_RESOURCES_PATH}/{s}" for s in self.path_screenshots]

        return []

    @property
    def has_simple_single_file(self) -> bool:
        return not self.multi_file and self.top_level_file_count == 1

    @property
    def has_nested_single_file(self) -> bool:
        return self.multi_file and self.top_level_file_count == 1

    @property
    def has_multiple_files(self) -> bool:
        return self.top_level_file_count > 1

    @property
    def fs_resources_path(self) -> str:
        return f"roms/{str(self.platform_id)}/{str(self.id)}"

    @property
    def path_cover_small(self) -> str:
        return (
            f"{FRONTEND_RESOURCES_PATH}/{self.path_cover_s}?ts={self.updated_at}"
            if self.path_cover_s
            else ""
        )

    @property
    def path_cover_large(self) -> str:
        return (
            f"{FRONTEND_RESOURCES_PATH}/{self.path_cover_l}?ts={self.updated_at}"
            if self.path_cover_l
            else ""
        )

    @property
    def path_video(self) -> str | None:
        return (
            (self.ss_metadata or {}).get("video_path")
            or (self.ss_metadata or {}).get("video_normalized_path")
            or (self.gamelist_metadata or {}).get("video_path")
            or (self.launchbox_metadata or {}).get("video_path")
        )

    @property
    def is_unidentified(self) -> bool:
        return (
            not self.igdb_id
            and not self.moby_id
            and not self.ss_id
            and not self.ra_id
            and not self.launchbox_id
            and not self.hasheous_id
            and not self.flashpoint_id
            and not self.hltb_id
            and not self.gamelist_id
            and not self.libretro_id
        )

    @property
    def is_identified(self) -> bool:
        return not self.is_unidentified

    def has_m3u_file(self) -> bool:
        """
        Check if the ROM has an M3U file associated with it.
        This is used for multi-disc games.
        """
        return any(file.file_extension.lower() == "m3u" for file in self.files)

    @property
    def youtube_video_id(self) -> str | None:
        igdb_video_id = (
            self.igdb_metadata.get("youtube_video_id", None)
            if self.igdb_metadata
            else None
        )
        lb_video_id = (
            self.launchbox_metadata.get("youtube_video_id", None)
            if self.launchbox_metadata
            else None
        )

        return igdb_video_id or lb_video_id

    @property
    def alternative_names(self) -> list[str]:
        return (
            (self.igdb_metadata or {}).get("alternative_names", None)
            or (self.moby_metadata or {}).get("alternate_titles", None)
            or (self.ss_metadata or {}).get("alternative_names", None)
            or []
        )

    @cached_property
    def merged_ra_metadata(self) -> dict[str, list] | None:
        if self.ra_metadata and "achievements" in self.ra_metadata:
            # Create a deep copy to avoid mutating the original metadata
            # This ensures that badge paths remain relative for filesystem operations
            # while the frontend receives absolute paths
            metadata_copy = copy.deepcopy(self.ra_metadata)
            for achievement in metadata_copy.get("achievements", []):
                achievement["badge_path_lock"] = (
                    f"{FRONTEND_RESOURCES_PATH}/{achievement['badge_path_lock']}"
                )
                achievement["badge_path"] = (
                    f"{FRONTEND_RESOURCES_PATH}/{achievement['badge_path']}"
                )
            return metadata_copy
        return self.ra_metadata

    # Used only during scan process
    @property
    def is_identifying(self) -> bool:
        return self._is_identifying or False

    @is_identifying.setter
    def is_identifying(self, value: bool) -> None:
        self._is_identifying = value

    def __repr__(self) -> str:
        return f"{self.fs_name} ({self.id})"
