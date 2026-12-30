"""The `Rom` aggregate root: identity, provider match ids and derived state.

Persistence (columns, relationships, table args) lives here; the derived
properties, validators and `__repr__` live in `RomPropertiesMixin`
(`_aggregate_properties.py`) to keep this module within the repository's
size target. Splitting the methods into a plain mixin, rather than the
columns, is safe because SQLAlchemy resolves `@validates`/`@declared_attr`
members anywhere in the mapped class's MRO, and plain `@property`/
`@cached_property` methods only need `self` at call time, long after the
class is fully assembled.

`has_soundtrack`/`multi_file`/`top_level_file_count` and the incarnation-token
event listeners need `RomFile` as a real class (not just a type annotation),
so this module imports it eagerly. No other ROM-family class is needed
eagerly here; every other relationship resolves its target through the
shared SQLAlchemy declarative registry by name, the same way `Rom` already
relates to `Save`/`Screenshot`/`State`/`Collection` in their own modules.
"""

from __future__ import annotations

import secrets
from collections.abc import Mapping, Sequence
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
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from models.base import (
    FILE_EXTENSION_MAX_LENGTH,
    FILE_NAME_MAX_LENGTH,
    FILE_PATH_MAX_LENGTH,
    BaseModel,
)
from models.rom._aggregate_properties import RomPropertiesMixin
from models.rom._file import RomFile
from models.rom._shared import INCARNATION_TOKEN_LENGTH, NAME_SORT_KEY_MAX_LENGTH
from utils.database import CustomJSON
from utils.rom_source_key import rom_source_key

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
        RomOwnedMediaSelectionState,
    )
    from models.rom._social import RomNote, RomUser
    from models.rom._source_identity import RomSourceDirectoryIdentity


class Rom(RomPropertiesMixin, BaseModel):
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
        Index("idx_roms_platform_id_fs_name", "platform_id", "fs_name"),
        Index(
            "uq_roms_platform_source_key", "platform_id", "fs_source_key", unique=True
        ),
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
    fs_source_key: Mapped[str] = mapped_column(String(64), nullable=False)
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
    # Libretro has no descriptive metadata, but its separately managed title
    # screen needs the same durable URL/path contract as ScreenScraper and
    # local gamelist media.
    libretro_metadata: Mapped[dict[str, Any] | None] = mapped_column(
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
    active_owned_logo_media_id: Mapped[int | None] = mapped_column(
        ForeignKey("rom_owned_media.id", ondelete="SET NULL"), default=None
    )
    active_owned_hero_media_id: Mapped[int | None] = mapped_column(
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
    active_owned_logo_media: Mapped["RomOwnedMedia | None"] = relationship(
        foreign_keys=[active_owned_logo_media_id], post_update=True
    )
    active_owned_hero_media: Mapped["RomOwnedMedia | None"] = relationship(
        foreign_keys=[active_owned_hero_media_id], post_update=True
    )
    owned_media_placements: Mapped[list[RomOwnedMediaPlacement]] = relationship(
        lazy="raise",
        back_populates="rom",
        cascade="all, delete-orphan",
        order_by="RomOwnedMediaPlacement.position",
    )
    owned_media_selection_states: Mapped[list["RomOwnedMediaSelectionState"]] = (
        relationship(
            lazy="raise",
            back_populates="rom",
            cascade="all, delete-orphan",
            order_by="RomOwnedMediaSelectionState.id",
        )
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
    source_directory_identity: Mapped["RomSourceDirectoryIdentity | None"] = (
        relationship(
            lazy="raise",
            back_populates="rom",
            cascade="all, delete-orphan",
            single_parent=True,
            uselist=False,
        )
    )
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


def _assign_fresh_incarnation_token(_mapper, _connection, target) -> None:
    target.incarnation_token = secrets.token_hex(16)


def _reject_incarnation_token_update(_mapper, _connection, target) -> None:
    if sa_inspect(target).attrs.incarnation_token.history.has_changes():
        raise ValueError("incarnation token is immutable")


def _assign_rom_source_key(_mapper, _connection, target) -> None:
    target.fs_source_key = rom_source_key(target.fs_path, target.fs_name)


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


def _require_bulk_source_key(_connection, statement, multiparams, params, _options):
    table = getattr(statement, "table", None)
    if (
        not getattr(statement, "is_update", False)
        or getattr(table, "key", None) != "roms"
    ):
        return
    values = getattr(statement, "_values", None)
    statement_keys = (
        {getattr(column, "key", column) for column in values}
        if isinstance(values, Mapping)
        else set()
    )
    mappings = list(_iter_parameter_mappings((multiparams, params))) or [{}]
    for mapping in mappings:
        keys = statement_keys | {getattr(column, "key", column) for column in mapping}
        source_changed = bool({"fs_path", "fs_name"} & keys)
        if source_changed != ("fs_source_key" in keys):
            raise ValueError("rom_source_key_must_match_identity")


for _catalog_model in (Rom, RomFile):
    event.listen(_catalog_model, "before_insert", _assign_fresh_incarnation_token)
    event.listen(_catalog_model, "before_update", _reject_incarnation_token_update)
event.listen(Rom, "before_insert", _assign_rom_source_key)
event.listen(Rom, "before_update", _assign_rom_source_key)
event.listen(Engine, "before_execute", _reject_bulk_incarnation_token_update)
event.listen(Engine, "before_execute", _require_bulk_source_key)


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
