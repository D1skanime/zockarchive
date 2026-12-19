"""Eager-loading policies for catalog ROM response shapes.

The policies live outside the catalog mutation handler so response hydration is
owned in one place while the public decorators remain import-compatible.
"""

import functools

from sqlalchemy import select
from sqlalchemy.orm import joinedload, load_only, noload, selectinload, undefer

from models.assets import Save, Screenshot, State
from models.rom import (
    Rom,
    RomComponent,
    RomComponentManifestMember,
    RomComponentOwnedMedia,
    RomFile,
    RomMetadata,
    RomOwnedMedia,
    RomUser,
)


def with_details(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        kwargs["query"] = select(Rom).options(
            selectinload(Rom.platform),
            selectinload(Rom.saves).options(noload(Save.rom), noload(Save.user)),
            selectinload(Rom.states).options(noload(State.rom), noload(State.user)),
            selectinload(Rom.screenshots).options(noload(Screenshot.rom)),
            selectinload(Rom.rom_users).options(noload(RomUser.rom)),
            selectinload(Rom.metadatum).options(noload(RomMetadata.rom)),
            selectinload(Rom.files).options(
                joinedload(RomFile.rom).load_only(Rom.fs_path, Rom.fs_name),
                selectinload(RomFile.track_meta),
            ),
            selectinload(Rom.components).options(
                selectinload(RomComponent.manifest_members).selectinload(
                    RomComponentManifestMember.source_versions
                ),
                selectinload(RomComponent.component_metadata),
                selectinload(RomComponent.local_media),
                selectinload(RomComponent.owned_media).selectinload(
                    RomComponentOwnedMedia.placements
                ),
            ),
            selectinload(Rom.owned_media).selectinload(RomOwnedMedia.placements),
            selectinload(Rom.owned_media_placements),
            selectinload(Rom.local_background_audio),
            selectinload(Rom.owned_background_audio),
            selectinload(Rom.sibling_roms).options(
                noload(Rom.platform),
                noload(Rom.metadatum),
                selectinload(Rom.rom_users).options(noload(RomUser.rom)),
                load_only(
                    Rom.id,
                    Rom.name,
                    Rom.platform_id,
                    Rom.fs_name_no_tags,
                    Rom.fs_name_no_ext,
                ),
            ),
            selectinload(Rom.collections),
            selectinload(Rom.notes),
            undefer(Rom.multi_file),
            undefer(Rom.top_level_file_count),
            undefer(Rom.has_soundtrack),
        )
        return func(*args, **kwargs)

    return wrapper


def with_simple_details(func):
    """Apply the gallery-card hydration policy to a ROM query."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        kwargs["query"] = select(Rom).options(
            selectinload(Rom.platform),
            selectinload(Rom.rom_users).options(noload(RomUser.rom)),
            selectinload(Rom.metadatum).options(noload(RomMetadata.rom)),
            selectinload(Rom.files).options(
                joinedload(RomFile.rom).load_only(Rom.fs_path, Rom.fs_name),
                selectinload(RomFile.track_meta),
            ),
            selectinload(Rom.components).options(
                selectinload(RomComponent.manifest_members).selectinload(
                    RomComponentManifestMember.source_versions
                ),
                selectinload(RomComponent.component_metadata),
                selectinload(RomComponent.local_media),
                selectinload(RomComponent.owned_media).selectinload(
                    RomComponentOwnedMedia.placements
                ),
            ),
            selectinload(Rom.owned_media),
            selectinload(Rom.owned_media_placements),
            selectinload(Rom.sibling_roms).options(
                noload(Rom.platform),
                noload(Rom.metadatum),
                selectinload(Rom.rom_users).options(noload(RomUser.rom)),
                load_only(
                    Rom.id,
                    Rom.name,
                    Rom.platform_id,
                    Rom.fs_name_no_tags,
                    Rom.fs_name_no_ext,
                ),
            ),
            selectinload(Rom.notes),
            undefer(Rom.multi_file),
            undefer(Rom.top_level_file_count),
            undefer(Rom.has_soundtrack),
        )
        return func(*args, **kwargs)

    return wrapper
