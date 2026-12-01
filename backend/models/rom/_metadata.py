"""Raw per-ROM provider metadata and the narrow `roms_facets` filter mirror.

`METADATA_SOURCE_COLUMNS` / `METADATA_SOURCE_FACET_COLUMNS` need `Rom` and
`RomFacets` as real columns (not just a type annotation), so this module is
imported after `models.rom._aggregate` has fully defined `Rom`.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    TIMESTAMP,
    BigInteger,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import InstrumentedAttribute, Mapped, mapped_column, relationship

from models.base import BaseModel
from models.rom._aggregate import Rom
from utils.database import CustomJSON


class RomMetadata(BaseModel):
    # Canonical provider-qualified facet identities stay in raw provider JSON.
    __tablename__ = "roms_metadata"

    rom_id: Mapped[int] = mapped_column(
        ForeignKey("roms.id", ondelete="CASCADE"), primary_key=True
    )

    genres: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    franchises: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    collections: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    companies: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    main_developer: Mapped[str | None] = mapped_column(String(length=255), default=None)
    publishers: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=list)
    themes: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=list)
    genre_ids: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=list)
    theme_ids: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=list)
    genre_options: Mapped[list[dict] | None] = mapped_column(CustomJSON(), default=list)
    theme_options: Mapped[list[dict] | None] = mapped_column(CustomJSON(), default=list)
    company_roles: Mapped[list[dict] | None] = mapped_column(CustomJSON(), default=list)
    game_modes: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    age_ratings: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    player_count: Mapped[str | None] = mapped_column(String(length=100), default="1")
    first_release_date: Mapped[int | None] = mapped_column(BigInteger(), default=None)
    pc_release_date: Mapped[int | None] = mapped_column(BigInteger(), default=None)
    average_rating: Mapped[float | None] = mapped_column(default=None)

    rom: Mapped[Rom] = relationship(
        lazy="joined", back_populates="metadatum", viewonly=True
    )


class RomFacets(BaseModel):
    """Narrow mirror of the per-ROM values that back the filter dropdowns.

    The same values live on `roms` (as STORED generated columns, plus the
    region/language/tag columns), but those rows also carry the raw provider
    metadata blobs, so aggregating them reads the whole multi-gigabyte table.
    This table holds a few MB of the same data and is kept in sync by triggers
    on `roms`, so no write path has to remember to update it.
    """

    __tablename__ = "roms_facets"

    __table_args__ = (Index("idx_roms_facets_platform_id", "platform_id"),)

    rom_id: Mapped[int] = mapped_column(
        ForeignKey("roms.id", ondelete="CASCADE"), primary_key=True
    )
    platform_id: Mapped[int] = mapped_column(Integer(), nullable=False)

    genres: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    franchises: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    collections: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    companies: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    game_modes: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    age_ratings: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    player_count: Mapped[str | None] = mapped_column(String(length=100), default="1")
    regions: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    languages: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])
    tags: Mapped[list[str] | None] = mapped_column(CustomJSON(), default=[])

    # Provider match ids, mirrored so the Server Stats coverage breakdown counts
    # them here instead of scanning `roms`. A populated column means a match.
    igdb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    ss_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    moby_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    launchbox_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    ra_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    hasheous_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    tgdb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    flashpoint_id: Mapped[str | None] = mapped_column(String(length=100), default=None)
    hltb_id: Mapped[int | None] = mapped_column(Integer(), default=None)
    gamelist_id: Mapped[str | None] = mapped_column(String(length=100), default=None)
    libretro_id: Mapped[str | None] = mapped_column(String(length=64), default=None)
    steam_id: Mapped[int | None] = mapped_column(Integer(), default=None)

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )


# Maps a metadata-source slug (matching the MetadataSource enum) to the Rom
# column holding that source's match id. A populated column means the ROM
# matched that source. Shared by the stats coverage breakdown and the gallery
# "metadata provider" filter. Sources without a per-ROM match id (e.g. sgdb
# covers, playmatch) are intentionally absent.
METADATA_SOURCE_COLUMNS: dict[str, InstrumentedAttribute] = {
    "igdb": Rom.igdb_id,
    "ss": Rom.ss_id,
    "moby": Rom.moby_id,
    "steam": Rom.steam_id,
    "launchbox": Rom.launchbox_id,
    "ra": Rom.ra_id,
    "hasheous": Rom.hasheous_id,
    "tgdb": Rom.tgdb_id,
    "flashpoint": Rom.flashpoint_id,
    "hltb": Rom.hltb_id,
    "gamelist": Rom.gamelist_id,
    "libretro": Rom.libretro_id,
}

# Same slugs mapped to the `roms_facets` mirror columns. The stats coverage
# breakdown counts these off the narrow mirror instead of scanning `roms`.
METADATA_SOURCE_FACET_COLUMNS: dict[str, InstrumentedAttribute] = {
    "igdb": RomFacets.igdb_id,
    "ss": RomFacets.ss_id,
    "moby": RomFacets.moby_id,
    "steam": RomFacets.steam_id,
    "launchbox": RomFacets.launchbox_id,
    "ra": RomFacets.ra_id,
    "hasheous": RomFacets.hasheous_id,
    "tgdb": RomFacets.tgdb_id,
    "flashpoint": RomFacets.flashpoint_id,
    "hltb": RomFacets.hltb_id,
    "gamelist": RomFacets.gamelist_id,
    "libretro": RomFacets.libretro_id,
}
