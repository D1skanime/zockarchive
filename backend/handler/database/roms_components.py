"""PC component metadata, local/provider media and note mutations.

Covers the DLC/update/hotfix/extra component CRUD surface: metadata-candidate
application, locally-reviewed manifest-member media, provider-sourced owned
media (including the scan-time dedup reconciliation) and per-component notes.
ROM-level owned media lives in `roms_media.py` instead; this module only
mutates component-scoped state.
"""

from datetime import datetime, timezone
from typing import Any, NamedTuple

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, selectinload

from decorators.database import begin_session
from models.rom import (
    Rom,
    RomComponent,
    RomComponentKind,
    RomComponentLocalMedia,
    RomComponentLocalMediaRole,
    RomComponentMetadata,
    RomComponentNote,
    RomComponentOwnedMedia,
    RomComponentOwnedMediaOrigin,
    RomComponentOwnedMediaRole,
)
from models.user import User


class AppliedPcLocalMedia(NamedTuple):
    rom: Rom
    media: RomComponentLocalMedia
    replaced_owned_paths: list[str]


class AppliedPcComponentOwnedMedia(NamedTuple):
    media: RomComponentOwnedMedia
    replaced_owned_paths: list[str]


class ReconciledPcComponentOwnedMedia(NamedTuple):
    component: RomComponent
    unreferenced_owned_paths: list[str]


class RomComponentMutationMixin:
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

    @staticmethod
    def _get_pc_dlc_component(
        session: Session,
        rom_id: int,
        component_id: int,
        expected_updated_at: datetime | None = None,
        *,
        with_owned_media: bool = False,
        with_notes: bool = False,
    ) -> RomComponent | None:
        options = []
        if with_owned_media:
            options.append(
                selectinload(RomComponent.owned_media).selectinload(
                    RomComponentOwnedMedia.placements
                )
            )
        if with_notes:
            options.append(selectinload(RomComponent.notes))
        predicates = [
            RomComponent.id == component_id,
            RomComponent.rom_id == rom_id,
            RomComponent.kind.in_((RomComponentKind.DLC, RomComponentKind.EXTRA)),
        ]
        if expected_updated_at is not None:
            predicates.append(RomComponent.updated_at == expected_updated_at)
        return session.scalar(
            select(RomComponent).options(*options).where(and_(*predicates))
        )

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

    @begin_session
    def get_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> list[RomComponentOwnedMedia]:
        if session.get(User, user_id) is None:
            return []
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, with_owned_media=True
        )
        return list(component.owned_media) if component is not None else []

    @begin_session
    def create_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        expected_updated_at: datetime,
        role: RomComponentOwnedMediaRole,
        mime_type: str,
        owned_path: str,
        origin: RomComponentOwnedMediaOrigin,
        provider: str | None = None,
        provider_media_id: str | None = None,
        content_sha256: str | None = None,
        session: Session = None,  # type: ignore
    ) -> AppliedPcComponentOwnedMedia | None:
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None

        if origin == RomComponentOwnedMediaOrigin.PROVIDER and provider:
            existing = next(
                (
                    item
                    for item in component.owned_media
                    if item.origin == origin
                    and item.provider == provider
                    and item.role == role
                    and (
                        (
                            provider_media_id is not None
                            and item.provider_media_id == provider_media_id
                        )
                        or (
                            content_sha256 is not None
                            and item.content_sha256 == content_sha256
                        )
                    )
                ),
                None,
            )
            if existing is not None:
                replaced_owned_paths = (
                    [existing.owned_path] if existing.owned_path != owned_path else []
                )
                existing.mime_type = mime_type
                existing.owned_path = owned_path
                existing.provider_media_id = provider_media_id
                existing.content_sha256 = content_sha256
                component.updated_at = datetime.now(timezone.utc)
                session.flush()
                return AppliedPcComponentOwnedMedia(existing, replaced_owned_paths)

        replaced_owned_paths = []
        if role not in {
            RomComponentOwnedMediaRole.GALLERY,
            RomComponentOwnedMediaRole.SCREENSHOT,
            RomComponentOwnedMediaRole.SOUNDTRACK,
            RomComponentOwnedMediaRole.COVER,
        }:
            for existing in component.owned_media:
                if existing.role != role:
                    continue
                if existing.owned_path != owned_path:
                    replaced_owned_paths.append(existing.owned_path)
                session.delete(existing)
            session.flush()

        media = RomComponentOwnedMedia(
            component_id=component.id,
            role=role,
            mime_type=mime_type,
            owned_path=owned_path,
            origin=origin,
            provider=provider,
            provider_media_id=provider_media_id,
            content_sha256=content_sha256,
        )
        session.add(media)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedPcComponentOwnedMedia(media, replaced_owned_paths)

    @begin_session
    def import_pc_component_provider_media(
        self,
        rom_id: int,
        component_id: int,
        expected_updated_at: datetime,
        role: RomComponentOwnedMediaRole,
        mime_type: str,
        owned_path: str,
        provider: str,
        provider_media_id: str,
        content_sha256: str | None = None,
        session: Session = None,  # type: ignore
    ) -> AppliedPcComponentOwnedMedia | None:
        """Record one idempotent scan-imported provider asset for its current DLC."""
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None

        existing = next(
            (
                item
                for item in component.owned_media
                if item.origin == RomComponentOwnedMediaOrigin.PROVIDER
                and item.provider == provider
                and item.role == role
                and (
                    item.provider_media_id == provider_media_id
                    or (
                        content_sha256 is not None
                        and item.content_sha256 == content_sha256
                    )
                )
            ),
            None,
        )
        if existing is not None:
            replaced_owned_paths = (
                [existing.owned_path] if existing.owned_path != owned_path else []
            )
            existing.mime_type = mime_type
            existing.owned_path = owned_path
            existing.provider_media_id = provider_media_id
            existing.content_sha256 = content_sha256
            component.updated_at = datetime.now(timezone.utc)
            session.flush()
            return AppliedPcComponentOwnedMedia(existing, replaced_owned_paths)

        replaced_owned_paths = []
        if role not in {
            RomComponentOwnedMediaRole.COVER,
            RomComponentOwnedMediaRole.SCREENSHOT,
        }:
            for existing in component.owned_media:
                if (
                    existing.origin == RomComponentOwnedMediaOrigin.PROVIDER
                    and existing.role == role
                ):
                    if existing.owned_path != owned_path:
                        replaced_owned_paths.append(existing.owned_path)
                    session.delete(existing)
            session.flush()

        media = RomComponentOwnedMedia(
            component_id=component.id,
            role=role,
            mime_type=mime_type,
            owned_path=owned_path,
            origin=RomComponentOwnedMediaOrigin.PROVIDER,
            provider=provider,
            provider_media_id=provider_media_id,
            content_sha256=content_sha256,
        )
        session.add(media)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedPcComponentOwnedMedia(media, replaced_owned_paths)

    @begin_session
    def get_pc_component_provider_media_for_reconciliation(
        self,
        rom_id: int,
        component_id: int,
        session: Session = None,  # type: ignore
    ) -> list[RomComponentOwnedMedia]:
        component = session.scalar(
            select(RomComponent)
            .options(
                selectinload(RomComponent.owned_media).selectinload(
                    RomComponentOwnedMedia.placements
                )
            )
            .where(
                and_(
                    RomComponent.id == component_id,
                    RomComponent.rom_id == rom_id,
                    RomComponent.kind == RomComponentKind.DLC,
                )
            )
        )
        if component is None:
            return []
        return [
            item
            for item in component.owned_media
            if item.origin == RomComponentOwnedMediaOrigin.PROVIDER and item.provider
        ]

    @begin_session
    def reconcile_pc_component_provider_media(
        self,
        rom_id: int,
        component_id: int,
        expected_updated_at: datetime,
        content_hashes: dict[int, str],
        session: Session = None,  # type: ignore
    ) -> ReconciledPcComponentOwnedMedia | None:
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None

        changed = False
        groups: dict[
            tuple[str, RomComponentOwnedMediaRole, str], list[RomComponentOwnedMedia]
        ] = {}
        for media in component.owned_media:
            if (
                media.origin != RomComponentOwnedMediaOrigin.PROVIDER
                or not media.provider
            ):
                continue
            digest = content_hashes.get(media.id, media.content_sha256)
            if not digest:
                continue
            if media.content_sha256 != digest:
                media.content_sha256 = digest
                changed = True
            groups.setdefault((media.provider, media.role, digest), []).append(media)

        cleanup_paths: list[str] = []
        deleted_media_ids: set[int] = set()
        for group in groups.values():
            if len(group) < 2:
                continue
            canonical = min(
                group,
                key=lambda item: (
                    0 if item.placements else 1,
                    min(
                        (placement.position for placement in item.placements),
                        default=10**9,
                    ),
                    item.created_at,
                    item.id,
                ),
            )
            canonical_placement = next(iter(canonical.placements), None)
            for duplicate in group:
                if duplicate is canonical:
                    continue
                duplicate_placement = next(iter(duplicate.placements), None)
                if duplicate_placement is not None:
                    if canonical_placement is None:
                        duplicate_placement.media_id = canonical.id
                        canonical_placement = duplicate_placement
                    else:
                        session.delete(duplicate_placement)
                if duplicate.owned_path != canonical.owned_path:
                    cleanup_paths.append(duplicate.owned_path)
                session.delete(duplicate)
                deleted_media_ids.add(duplicate.id)
                changed = True

        if changed:
            session.flush()
            remaining_paths = {
                media.owned_path
                for media in component.owned_media
                if media.id not in deleted_media_ids
            }
            cleanup_paths = [
                path
                for path in dict.fromkeys(cleanup_paths)
                if path not in remaining_paths
            ]
            placements = sorted(
                (
                    placement
                    for media in component.owned_media
                    for placement in media.placements
                    if media not in session.deleted
                ),
                key=lambda placement: placement.position,
            )
            for placement in placements:
                placement.position += len(placements) + 1
            session.flush()
            for position, placement in enumerate(placements):
                placement.position = position
            component.updated_at = datetime.now(timezone.utc)
            session.flush()

        return ReconciledPcComponentOwnedMedia(component, cleanup_paths)

    @begin_session
    def update_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        media_id: int,
        expected_updated_at: datetime,
        role: RomComponentOwnedMediaRole,
        mime_type: str,
        owned_path: str,
        origin: RomComponentOwnedMediaOrigin,
        provider: str | None = None,
        provider_media_id: str | None = None,
        session: Session = None,  # type: ignore
    ) -> AppliedPcComponentOwnedMedia | None:
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None
        media = next(
            (item for item in component.owned_media if item.id == media_id), None
        )
        if media is None:
            return None

        replaced_owned_paths = (
            [media.owned_path] if media.owned_path != owned_path else []
        )
        media.role = role
        media.mime_type = mime_type
        media.owned_path = owned_path
        media.origin = origin
        media.provider = provider
        media.provider_media_id = provider_media_id
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return AppliedPcComponentOwnedMedia(media, replaced_owned_paths)

    @begin_session
    def delete_pc_component_owned_media(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        media_id: int,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> str | None:
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session,
            rom_id,
            component_id,
            expected_updated_at,
            with_owned_media=True,
        )
        if component is None:
            return None
        media = next(
            (item for item in component.owned_media if item.id == media_id), None
        )
        if media is None:
            return None
        if component.active_owned_cover_media_id == media_id:
            component.active_owned_cover_media_id = None
        owned_path = media.owned_path
        session.delete(media)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return owned_path

    @begin_session
    def get_pc_component_notes(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> list[RomComponentNote]:
        if session.get(User, user_id) is None:
            return []
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, with_notes=True
        )
        if component is None:
            return []
        return [
            note
            for note in component.notes
            if note.user_id == user_id or note.is_public
        ]

    @begin_session
    def create_pc_component_note(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        expected_updated_at: datetime,
        title: str,
        content: str = "",
        is_public: bool = False,
        tags: list[str] | None = None,
        session: Session = None,  # type: ignore
    ) -> RomComponentNote | None:
        if session.get(User, user_id) is None:
            return None
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, expected_updated_at
        )
        if component is None:
            return None
        note = RomComponentNote(
            component_id=component.id,
            user_id=user_id,
            title=title,
            content=content,
            is_public=is_public,
            tags=tags or [],
        )
        session.add(note)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return note

    @begin_session
    def update_pc_component_note(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        note_id: int,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
        **fields: Any,
    ) -> RomComponentNote | None:
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, expected_updated_at
        )
        if component is None:
            return None
        note = session.scalar(
            select(RomComponentNote).where(
                and_(
                    RomComponentNote.id == note_id,
                    RomComponentNote.component_id == component.id,
                    RomComponentNote.user_id == user_id,
                )
            )
        )
        if note is None:
            return None
        for field in ("title", "content", "is_public", "tags"):
            if field in fields:
                setattr(note, field, fields[field])
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return note

    @begin_session
    def delete_pc_component_note(
        self,
        rom_id: int,
        component_id: int,
        user_id: int,
        note_id: int,
        expected_updated_at: datetime,
        session: Session = None,  # type: ignore
    ) -> bool:
        component = self._get_pc_dlc_component(
            session, rom_id, component_id, expected_updated_at
        )
        if component is None:
            return False
        note = session.scalar(
            select(RomComponentNote).where(
                and_(
                    RomComponentNote.id == note_id,
                    RomComponentNote.component_id == component.id,
                    RomComponentNote.user_id == user_id,
                )
            )
        )
        if note is None:
            return False
        session.delete(note)
        component.updated_at = datetime.now(timezone.utc)
        session.flush()
        return True
