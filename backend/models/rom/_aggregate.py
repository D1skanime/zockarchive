"""The `Rom` aggregate root: identity, provider match ids and derived state.

`has_soundtrack`/`multi_file`/`top_level_file_count` and the incarnation-token
event listeners need `RomFile` as a real class (not just a type annotation),
so this module imports it eagerly. No other ROM-family class is needed
eagerly here; every other relationship resolves its target through the
shared SQLAlchemy declarative registry by name, the same way `Rom` already
relates to `Save`/`Screenshot`/`State`/`Collection` in their own modules.
"""

from __future__ import annotations

import copy
import secrets
from collections.abc import Mapping, Sequence
from functools import cached_property
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    and_,
    event,
    func,
)
from sqlalchemy import inspect as sa_inspect
from sqlalchemy import (
    or_,
    select,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import (
    Mapped,
    column_property,
    declared_attr,
    mapped_column,
    relationship,
    validates,
)

from config import FRONTEND_RESOURCES_PATH
from models.base import (
    FILE_EXTENSION_MAX_LENGTH,
    FILE_NAME_MAX_LENGTH,
    FILE_PATH_MAX_LENGTH,
    BaseModel,
    compute_file_name_parts,
)
from models.rom._file import RomFile
from models.rom._shared import (
    INCARNATION_TOKEN_LENGTH,
    NAME_SORT_KEY_MAX_LENGTH,
    RomFileCategory,
    compute_name_sort_key,
)
from utils.database import CustomJSON

if TYPE_CHECKING:
    from models.assets import Save, Screenshot, State
    from models.collection import Collection
    from models.download_archive_set import DownloadArchiveSet
    from models.platform import Platform
    from models.rom._component import RomComponent
    from models.rom._file import RomLocalBackgroundAudio
    from models.rom._metadata import RomMetadata
    from models.rom._owned_media import (
        RomOwnedBackgroundAudio,
        RomOwnedMedia,
        RomOwnedMediaPlacement,
    )
    from models.rom._social import RomNote, RomUser


class Rom(BaseModel):
    __tablename__ = "roms"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    igdb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    sgdb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    moby_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    ss_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    ra_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    launchbox_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    hasheous_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    tgdb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    flashpoint_id: Mapped[str | None] = mapped_column(String(length=100), default=None)
    hltb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    gamelist_id: Mapped[str | None] = mapped_column(String(length=100), default=None)
    libretro_id: Mapped[str | None] = mapped_column(String(length=64), default=None)
    steam_id: Mapped[int | None] = mapped_column(Integer(), default=None)

    __table_args__ = (
        Index("uq_roms_incarnation_token", "incarnation_token", unique=True),
        # Enforce unique fs name per platform to avoid duplicates
        Index("idx_roms_platform_id_fs_name", "platform_id", "fs_name", unique=True),
        # Covers the sibling_roms view self-join and the group_by_meta_id dedup
        # window. Both read only these columns, so the index has to carry every
        # one of them: a single missing column (flashpoint_id or fs_name_no_ext,
        # the window's partition tail and sort tiebreaker) drops the plan to a
        # full scan of the wide roms row, JSON metadata blobs included.
        Index(
            "idx_roms_sibling_cover",
            "platform_id",
            "igdb_id",
            "moby_id",
            "ss_id",
            "launchbox_id",
            "ra_id",
            "hasheous_id",
            "tgdb_id",
            "flashpoint_id",
            "fs_name_no_ext",
            "id",
        ),
        Index("idx_roms_platform_fs_size", "platform_id", "fs_size_bytes"),
        Index("idx_roms_missing_from_fs", "missing_from_fs", "name_sort_key"),
        Index("idx_roms_name", "name"),
        Index("idx_roms_name_sort_key", "name_sort_key"),
        Index("idx_roms_igdb_id", "igdb_id"),
        Index("idx_roms_moby_id", "moby_id"),
        Index("idx_roms_ss_id", "ss_id"),
        Index("idx_roms_ra_id", "ra_id"),
        Index("idx_roms_sgdb_id", "sgdb_id"),
        Index("idx_roms_launchbox_id", "launchbox_id"),
        Index("idx_roms_hasheous_id", "hasheous_id"),
        Index("idx_roms_tgdb_id", "tgdb_id"),
        Index("idx_roms_flashpoint_id", "flashpoint_id"),
        Index("idx_roms_hltb_id", "hltb_id"),
        Index("idx_roms_gamelist_id", "gamelist_id"),
        Index("idx_roms_libretro_id", "libretro_id"),
        # Searching the gallery by a hash digest
        Index("idx_roms_crc_hash", "crc_hash"),
        Index("idx_roms_md5_hash", "md5_hash"),
        Index("idx_roms_sha1_hash", "sha1_hash"),
        Index("idx_roms_ra_hash", "ra_hash"),
    )

    fs_name: Mapped[str] = mapped_column(String(length=FILE_NAME_MAX_LENGTH))
    incarnation_token: Mapped[str] = mapped_column(
        String(length=INCARNATION_TOKEN_LENGTH), nullable=False
    )
    fs_name_no_tags: Mapped[str] = mapped_column(String(length=FILE_NAME_MAX_LENGTH))
    fs_name_no_ext: Mapped[str] = mapped_column(String(length=FILE_NAME_MAX_LENGTH))
    fs_extension: Mapped[str] = mapped_column(String(length=FILE_EXTENSION_MAX_LENGTH))
    fs_path: Mapped[str] = mapped_column(String(length=FILE_PATH_MAX_LENGTH))
    fs_size_bytes: Mapped[int] = mapped_column(BigInteger(), default=0)

    name: Mapped[str | None] = mapped_column(String(length=350))
    name_sort_key: Mapped[str | None] = mapped_column(
        String(length=NAME_SORT_KEY_MAX_LENGTH), default=None
    )
    slug: Mapped[str | None] = mapped_column(String(length=400))
    summary: Mapped[str | None] = mapped_column(Text)
    igdb_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    moby_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    steam_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    ss_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    ra_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    launchbox_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    hasheous_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    flashpoint_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    hltb_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    gamelist_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )
    manual_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        CustomJSON(), default=dict
    )

    path_cover_s: Mapped[str | None] = mapped_column(Text, default="")
    path_cover_l: Mapped[str | None] = mapped_column(Text, default="")
    original_cover_path_s: Mapped[str | None] = mapped_column(Text, default="")
    original_cover_path_l: Mapped[str | None] = mapped_column(Text, default="")
    original_cover_url: Mapped[str | None] = mapped_column(Text, default="")
    active_owned_cover_media_id: Mapped[int | None] = mapped_column(
        ForeignKey("rom_owned_media.id", ondelete="SET NULL"), default=None
    )
    url_cover: Mapped[str | None] = mapped_column(
        Text, default="", doc="URL to cover image stored in IGDB"
    )

    path_manual: Mapped[str | None] = mapped_column(Text, default="")
    url_manual: Mapped[str | None] = mapped_column(
        Text, default="", doc="URL to manual stored in ScreenScraper"
    )

    path_screenshots: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    url_screenshots: Mapped[list[str] | None] = mapped_column(
        CustomJSON(), default=[], doc="URLs to screenshots stored in IGDB"
    )

    revision: Mapped[str | None] = mapped_column(String(length=100))
    version: Mapped[str | None] = mapped_column(String(length=100))
    regions: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    languages: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    tags: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])

    crc_hash: Mapped[str | None] = mapped_column(String(length=100))
    md5_hash: Mapped[str | None] = mapped_column(String(length=100))
    sha1_hash: Mapped[str | None] = mapped_column(String(length=100))
    ra_hash: Mapped[str | None] = mapped_column(String(length=100))

    missing_from_fs: Mapped[bool] = mapped_column(default=False, nullable=False)

    platform_id: Mapped[int] = mapped_column(
        ForeignKey("platforms.id", ondelete="CASCADE")
    )

    platform: Mapped[Platform] = relationship(lazy="joined", back_populates="roms")
    sibling_roms: Mapped[list[Rom]] = relationship(
        secondary="sibling_roms",
        primaryjoin="Rom.id == SiblingRom.rom_id",
        secondaryjoin="Rom.id == SiblingRom.sibling_rom_id",
        lazy="raise",
    )
    files: Mapped[list[RomFile]] = relationship(lazy="raise", back_populates="rom")
    components: Mapped[list[RomComponent]] = relationship(
        lazy="raise",
        back_populates="rom",
        cascade="all, delete-orphan",
        order_by="RomComponent.relative_path",
    )
    owned_media: Mapped[list["RomOwnedMedia"]] = relationship(
        lazy="raise",
        back_populates="rom",
        cascade="all, delete-orphan",
        order_by="RomOwnedMedia.id",
        foreign_keys="RomOwnedMedia.rom_id",
    )
    active_owned_cover_media: Mapped["RomOwnedMedia | None"] = relationship(
        foreign_keys=[active_owned_cover_media_id], post_update=True
    )
    owned_media_placements: Mapped[list[RomOwnedMediaPlacement]] = relationship(
        lazy="raise",
        back_populates="rom",
        cascade="all, delete-orphan",
        order_by="RomOwnedMediaPlacement.position",
    )
    local_background_audio: Mapped[list["RomLocalBackgroundAudio"]] = relationship(
        lazy="raise",
        back_populates="rom",
        cascade="all, delete-orphan",
        order_by="RomLocalBackgroundAudio.rom_file_id",
    )
    owned_background_audio: Mapped[list[RomOwnedBackgroundAudio]] = relationship(
        lazy="raise",
        back_populates="rom",
        cascade="all, delete-orphan",
        order_by="RomOwnedBackgroundAudio.media_id",
    )
    download_archive_sets: Mapped[list[DownloadArchiveSet]] = relationship(
        lazy="raise",
        back_populates="rom",
        cascade="all, delete-orphan",
        order_by="DownloadArchiveSet.id",
    )
    saves: Mapped[list[Save]] = relationship(lazy="raise", back_populates="rom")
    states: Mapped[list[State]] = relationship(lazy="raise", back_populates="rom")
    screenshots: Mapped[list[Screenshot]] = relationship(
        lazy="raise", back_populates="rom"
    )
    rom_users: Mapped[list[RomUser]] = relationship(lazy="raise", back_populates="rom")
    notes: Mapped[list[RomNote]] = relationship(lazy="raise", back_populates="rom")
    metadatum: Mapped["RomMetadata"] = relationship(
        lazy="joined", back_populates="rom", uselist=False, viewonly=True
    )
    collections: Mapped[list[Collection]] = relationship(
        "Collection",
        secondary="collections_roms",
        collection_class=set,
        lazy="raise",
        back_populates="roms",
    )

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

    if TYPE_CHECKING:
        # Defined out-of-line at module scope via column_property
        multi_file: Mapped[bool]
        top_level_file_count: Mapped[int]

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


def _assign_fresh_incarnation_token(_mapper, _connection, target) -> None:
    target.incarnation_token = secrets.token_hex(16)


def _reject_incarnation_token_update(_mapper, _connection, target) -> None:
    if sa_inspect(target).attrs.incarnation_token.history.has_changes():
        raise ValueError("incarnation token is immutable")


def _contains_incarnation_token(values: Mapping[object, object]) -> bool:
    return any(
        getattr(column, "key", column) == "incarnation_token" for column in values
    )


def _iter_parameter_mappings(value):
    if isinstance(value, Mapping):
        yield value
        return
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for item in value:
            yield from _iter_parameter_mappings(item)


def _is_catalog_update(statement) -> bool:
    if not getattr(statement, "is_update", False):
        return False
    table = getattr(statement, "table", None)
    if table is None:
        return False
    expected = {
        Rom.__table__.key: Rom.__table__,
        RomFile.__table__.key: RomFile.__table__,
    }.get(getattr(table, "key", None))
    if expected is None:
        return False
    return (
        table is expected
        or getattr(table, "original", None) is expected
        or getattr(table, "metadata", None) is expected.metadata
    )


def _reject_bulk_incarnation_token_update(
    _connection,
    statement,
    multiparams,
    params,
    _execution_options,
) -> None:
    if not _is_catalog_update(statement):
        return
    statement_values = getattr(statement, "_values", None)
    if isinstance(statement_values, Mapping) and _contains_incarnation_token(
        statement_values
    ):
        raise ValueError("incarnation token is immutable")
    if any(
        _contains_incarnation_token(mapping)
        for mapping in _iter_parameter_mappings((multiparams, params))
    ):
        raise ValueError("incarnation token is immutable")


for _catalog_model in (Rom, RomFile):
    event.listen(_catalog_model, "before_insert", _assign_fresh_incarnation_token)
    event.listen(_catalog_model, "before_update", _reject_incarnation_token_update)
event.listen(Engine, "before_execute", _reject_bulk_incarnation_token_update)


# Correlated scalar subqueries against rom_files, deferred and opt-in via `undefer`
# Revisit (real columns, JOIN/aggregate, or added indexes) if gallery latency regresses
_rom_full_path = func.concat(Rom.fs_path, "/", Rom.fs_name)

Rom.multi_file = column_property(
    select(RomFile.id)
    .where(
        and_(
            RomFile.rom_id == Rom.id,
            RomFile.file_path != Rom.fs_path,
        )
    )
    .correlate_except(RomFile)
    .exists()
    .select()
    .scalar_subquery(),
    deferred=True,
)

Rom.top_level_file_count = column_property(
    select(func.count(RomFile.id))
    .where(
        and_(
            RomFile.rom_id == Rom.id,
            or_(
                func.concat(RomFile.file_path, "/", RomFile.file_name)
                == _rom_full_path,
                RomFile.file_path == _rom_full_path,
            ),
        )
    )
    .correlate_except(RomFile)
    .scalar_subquery(),
    deferred=True,
)
