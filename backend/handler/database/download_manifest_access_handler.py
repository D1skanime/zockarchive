from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session, selectinload

from decorators.database import begin_session
from models.download_manifest import (
    DownloadManifest,
    DownloadManifestComponent,
    DownloadManifestMember,
    DownloadManifestOrder,
    DownloadManifestPlanEntry,
    DownloadManifestStatus,
)
from models.rom import RomComponent
from utils.datetime import to_utc

from .catalog_visibility import public_catalog_predicate
from .download_manifest_access import (
    transfer_manifest_member,
    transfer_manifest_plan_entry,
)


class DownloadManifestAccessMixin:
    """Read and invalidate persisted manifests using the handler mapping."""

    def filesystem_handler_for_rom(self, rom):
        raise NotImplementedError

    @begin_session
    def get_manifest(
        self,
        manifest_id: str,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> DownloadManifest | None:
        manifest = session.scalar(
            select(DownloadManifest)
            .options(
                selectinload(DownloadManifest.rom),
                selectinload(DownloadManifest.components)
                .joinedload(DownloadManifestComponent.component)
                .joinedload(RomComponent.rom),
                selectinload(DownloadManifest.components)
                .selectinload(DownloadManifestComponent.members)
                .joinedload(DownloadManifestMember.manifest_member),
                selectinload(DownloadManifest.components)
                .selectinload(DownloadManifestComponent.members)
                .selectinload(DownloadManifestMember.block_digests),
                selectinload(DownloadManifest.archive_entries),
                selectinload(DownloadManifest.order).selectinload(
                    DownloadManifestOrder.entries
                ),
            )
            .where(
                DownloadManifest.id == manifest_id,
                DownloadManifest.user_id == user_id,
                or_(
                    ~DownloadManifest.rom.has(),
                    DownloadManifest.rom.has(public_catalog_predicate()),
                ),
            )
        )
        if manifest is None or manifest.status is not DownloadManifestStatus.VALID:
            return manifest
        if datetime.now(timezone.utc) >= to_utc(manifest.expires_at):
            manifest.status = DownloadManifestStatus.EXPIRED
            return manifest
        filesystem = self.filesystem_handler_for_rom(manifest.rom)
        for component in manifest.components:
            for member in component.members:
                if (
                    filesystem.light_revalidate_download_manifest_member(
                        component.component.rom, member.manifest_member, member
                    )
                    == "SOURCE_CHANGED"
                ):
                    manifest.status = DownloadManifestStatus.SOURCE_CHANGED
                    return manifest
        return manifest

    @begin_session
    def get_transfer_manifest_member(
        self,
        manifest_id: str,
        user_id: int,
        public_id: str,
        session: Session = None,  # type: ignore
    ) -> DownloadManifestMember | None:
        return transfer_manifest_member(session, manifest_id, user_id, public_id)

    @begin_session
    def get_transfer_manifest_plan_entry(
        self,
        manifest_id: str,
        user_id: int,
        public_id: str,
        session: Session = None,  # type: ignore
    ) -> DownloadManifestPlanEntry | None:
        return transfer_manifest_plan_entry(session, manifest_id, user_id, public_id)

    @begin_session
    def revoke_manifest(
        self,
        manifest_id: str,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> bool:
        result = session.execute(
            update(DownloadManifest)
            .where(
                DownloadManifest.id == manifest_id,
                DownloadManifest.user_id == user_id,
                DownloadManifest.status == DownloadManifestStatus.VALID,
            )
            .values(status=DownloadManifestStatus.REVOKED)
        )
        return result.rowcount == 1

    def invalidate_archive_representation(self, manifest_id: str, user_id: int) -> bool:
        """Invalidate a representation when an in-flight source lease changes."""
        return self.revoke_manifest(manifest_id, user_id)

    @begin_session
    def mark_manifest_source_changed(
        self,
        manifest_id: str,
        user_id: int,
        session: Session = None,  # type: ignore
    ) -> bool:
        """Make an in-flight version mismatch terminal for this personal order."""
        result = session.execute(
            update(DownloadManifest)
            .where(
                DownloadManifest.id == manifest_id,
                DownloadManifest.user_id == user_id,
                DownloadManifest.status == DownloadManifestStatus.VALID,
            )
            .values(status=DownloadManifestStatus.SOURCE_CHANGED)
        )
        return result.rowcount == 1
