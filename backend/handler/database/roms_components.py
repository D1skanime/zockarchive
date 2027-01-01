"""PC component metadata-candidate application and locally-reviewed media.

Covers metadata-candidate application onto a DLC/update/hotfix/extra
component and local (manifest-member-sourced) image evidence. Owned-media
CRUD, provider-media import/reconciliation and notes live in
`roms_components_media.py`, `roms_components_provider_media.py` and
`roms_components_notes.py` respectively; `_get_pc_dlc_component`, shared by
all of them, stays on the concrete `DBRomsHandler` (see its docstring on
that class). ROM-level owned media lives in `roms_media.py` instead; this
module only mutates component-scoped state.
"""

from datetime import datetime, timezone
from typing import Any, NamedTuple

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, selectinload

from decorators.database import begin_session
from handler.database.catalog_rom_fence import lock_catalog_writer_rom
from models.rom import (
    DownloadCategory,
    Rom,
    RomComponent,
    RomComponentKind,
    RomComponentLocalMedia,
    RomComponentLocalMediaRole,
    RomComponentManifestMember,
    RomComponentMetadata,
)


class AppliedPcLocalMedia(NamedTuple):
    rom: Rom
    media: RomComponentLocalMedia
    replaced_owned_paths: list[str]


class RomComponentMutationMixin:
    @begin_session
    def set_manifest_member_download_category(
        self,
        rom_id: int,
        relative_path: str,
        category: DownloadCategory | None,
        reset_to_detected: bool = False,
        session: Session = None,  # type: ignore
    ) -> RomComponentManifestMember | None:
        """Store an operator category or clear it to restore scanner classification."""
        lock_catalog_writer_rom(session, rom_id)
        member = session.scalar(
            select(RomComponentManifestMember)
            .join(RomComponent)
            .where(
                RomComponent.rom_id == rom_id,
                RomComponentManifestMember.relative_path == relative_path,
                ~RomComponentManifestMember.missing_from_fs,
            )
        )
        if member is None:
            return None
        # Category null remains the established explicit Unassigned decision.
        # Resetting is a separate operation so scanner detection can be restored.
        member.manual_download_category = (
            None if reset_to_detected else category or DownloadCategory.UNASSIGNED
        )
        session.flush()
        session.refresh(member)
        return member

    @begin_session
    def apply_pc_component_metadata_candidate(
        self,
        rom_id: int,
        component_id: int,
        expected_updated_at: datetime,
        provider: str,
        data: dict[str, Any],
        session: Session = None,  # type: ignore
    ) -> RomComponent | None:
        lock_catalog_writer_rom(session, rom_id)
        component = session.scalar(
            select(RomComponent)
            .options(selectinload(RomComponent.component_metadata))
            .where(
                and_(
                    RomComponent.id == component_id,
                    RomComponent.rom_id == rom_id,
                    RomComponent.kind.in_(
                        (
                            RomComponentKind.BASE,
                            RomComponentKind.UPDATE,
                            RomComponentKind.DLC,
                            RomComponentKind.HOTFIX,
                            RomComponentKind.LANGUAGE_PACK,
                            RomComponentKind.EXTRA,
                        )
                    ),
                    RomComponent.updated_at == expected_updated_at,
                )
            )
        )
        if component is None:
            return None

        metadata = component.component_metadata
        if metadata is None:
            metadata = RomComponentMetadata(component_id=component.id)
            component.component_metadata = metadata
        for field in (
            "igdb_id",
            "moby_id",
            "sgdb_id",
            "launchbox_id",
            "steam_id",
            "name",
            "summary",
        ):
            if field in data:
                setattr(metadata, field, data[field])
        metadata.metadata_source = provider
        steam_metadata = data.get("steam_metadata")
        if isinstance(steam_metadata, dict):
            metadata.steam_metadata = steam_metadata
        provider_metadata = dict(metadata.provider_metadata or {})
        for field in (
            "igdb_metadata",
            "moby_metadata",
            "ss_metadata",
            "ra_metadata",
            "launchbox_metadata",
            "hasheous_metadata",
            "flashpoint_metadata",
            "hltb_metadata",
            "gamelist_metadata",
        ):
            value = data.get(field)
            if value is not None:
                provider_metadata[field] = value
        metadata.provider_metadata = provider_metadata
        igdb_metadata = data.get("igdb_metadata")
        if isinstance(igdb_metadata, dict):
            for field in (
                "main_developer",
                "publishers",
                "themes",
                "pc_release_date",
            ):
                if field in igdb_metadata:
                    setattr(metadata, field, igdb_metadata[field])
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        session.refresh(component)
        return component

    @begin_session
    def apply_pc_local_media(
        self,
        rom_id: int,
        expected_updated_at: datetime,
        component_id: int,
        member_id: int,
        role: RomComponentLocalMediaRole,
        owned_path: str,
        image_type: str,
        source_sha256: str,
        cover_small_path: str | None = None,
        session: Session = None,  # type: ignore
    ) -> AppliedPcLocalMedia | None:
        """Persist a reviewed image only when its manifest evidence remains current."""
        lock_catalog_writer_rom(session, rom_id)
        rom = session.scalar(
            select(Rom)
            .options(
                selectinload(Rom.components).options(
                    selectinload(RomComponent.manifest_members),
                    selectinload(RomComponent.component_metadata),
                    selectinload(RomComponent.local_media),
                )
            )
            .where(and_(Rom.id == rom_id, Rom.updated_at == expected_updated_at))
        )
        if rom is None:
            return None

        component = next(
            (item for item in rom.components if item.id == component_id), None
        )
        member = (
            next(
                (item for item in component.manifest_members if item.id == member_id),
                None,
            )
            if component
            else None
        )
        if member is None or member.sha256 != source_sha256:
            return None
        assert component is not None

        replaced_owned_paths: list[str] = []
        removed_existing_media = False
        for existing_component in rom.components:
            for existing_media in existing_component.local_media:
                replaces_role = role != RomComponentLocalMediaRole.GALLERY or (
                    existing_component.id == component.id
                    and existing_media.source_relative_path == member.relative_path
                )
                if existing_media.role == role and replaces_role:
                    if (
                        role != RomComponentLocalMediaRole.COVER
                        and existing_media.owned_path != owned_path
                    ):
                        replaced_owned_paths.append(existing_media.owned_path)
                    session.delete(existing_media)
                    removed_existing_media = True
        if removed_existing_media:
            session.flush()

        media = RomComponentLocalMedia(
            component_id=component.id,
            source_relative_path=member.relative_path,
            source_sha256=source_sha256,
            owned_path=owned_path,
            image_type=image_type,
            role=role,
        )
        session.add(media)
        if role == RomComponentLocalMediaRole.COVER:
            rom.path_cover_l = owned_path
            rom.path_cover_s = cover_small_path
        rom.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedPcLocalMedia(rom, media, replaced_owned_paths)

    @begin_session
    def get_pc_component_by_id(
        self,
        rom_id: int,
        component_id: int,
        session: Session = None,  # type: ignore
    ) -> RomComponent | None:
        return session.scalar(
            select(RomComponent)
            .options(
                selectinload(RomComponent.manifest_members),
                selectinload(RomComponent.component_metadata),
            )
            .where(
                and_(
                    RomComponent.id == component_id,
                    RomComponent.rom_id == rom_id,
                    RomComponent.kind.in_(
                        (
                            RomComponentKind.BASE,
                            RomComponentKind.UPDATE,
                            RomComponentKind.DLC,
                            RomComponentKind.HOTFIX,
                            RomComponentKind.LANGUAGE_PACK,
                            RomComponentKind.EXTRA,
                        )
                    ),
                )
            )
        )
