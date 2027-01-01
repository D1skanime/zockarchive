"""Focused manifest lookup helpers used by protected download endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from models.download_manifest import (
    DownloadManifest,
    DownloadManifestComponent,
    DownloadManifestMember,
    DownloadManifestOrder,
    DownloadManifestPlanEntry,
    DownloadManifestPlanEntryKind,
    DownloadManifestStatus,
)
from models.download_source_version import DownloadSourceVersion
from models.rom import RomComponent
from utils.datetime import to_utc

from .catalog_visibility import public_catalog_predicate


def transfer_manifest_member(
    session: Session,
    manifest_id: str,
    user_id: int,
    public_id: str,
) -> DownloadManifestMember | None:
    """Load one authorized transfer member and expire its manifest if necessary."""
    member = session.scalar(
        select(DownloadManifestMember)
        .join(DownloadManifestMember.component)
        .join(DownloadManifestComponent.manifest)
        .options(
            joinedload(DownloadManifestMember.manifest_member),
            joinedload(DownloadManifestMember.component)
            .joinedload(DownloadManifestComponent.component)
            .joinedload(RomComponent.rom),
            joinedload(DownloadManifestMember.component)
            .joinedload(DownloadManifestComponent.manifest)
            .joinedload(DownloadManifest.rom),
        )
        .where(
            DownloadManifest.id == manifest_id,
            DownloadManifest.user_id == user_id,
            or_(
                ~DownloadManifest.rom.has(),
                DownloadManifest.rom.has(public_catalog_predicate()),
            ),
            DownloadManifestMember.public_id == public_id,
        )
    )
    if member is None:
        return None

    manifest = member.component.manifest
    if manifest.status is DownloadManifestStatus.VALID and datetime.now(
        timezone.utc
    ) >= to_utc(manifest.expires_at):
        manifest.status = DownloadManifestStatus.EXPIRED
    return member


def transfer_manifest_plan_entry(
    session: Session,
    manifest_id: str,
    user_id: int,
    public_id: str,
) -> DownloadManifestPlanEntry | None:
    """Load one user-owned original or raw part without exposing its source path."""
    entry = session.scalar(
        select(DownloadManifestPlanEntry)
        .join(DownloadManifestPlanEntry.order)
        .join(DownloadManifestOrder.manifest)
        .options(
            joinedload(DownloadManifestPlanEntry.order).joinedload(
                DownloadManifestOrder.manifest
            ),
            joinedload(DownloadManifestPlanEntry.member).joinedload(
                DownloadManifestMember.manifest_member
            ),
            joinedload(DownloadManifestPlanEntry.member)
            .joinedload(DownloadManifestMember.component)
            .joinedload(DownloadManifestComponent.component)
            .joinedload(RomComponent.rom),
            joinedload(DownloadManifestPlanEntry.member)
            .joinedload(DownloadManifestMember.component)
            .joinedload(DownloadManifestComponent.manifest)
            .joinedload(DownloadManifest.rom),
            joinedload(DownloadManifestPlanEntry.source_version).selectinload(
                DownloadSourceVersion.block_digests
            ),
        )
        .where(
            DownloadManifest.id == manifest_id,
            DownloadManifest.user_id == user_id,
            or_(
                ~DownloadManifest.rom.has(),
                DownloadManifest.rom.has(public_catalog_predicate()),
            ),
            DownloadManifestPlanEntry.public_id == public_id,
            DownloadManifestPlanEntry.kind.in_(
                (
                    DownloadManifestPlanEntryKind.ARCHIVE_MEMBER,
                    DownloadManifestPlanEntryKind.ORIGINAL_COMPANION,
                    DownloadManifestPlanEntryKind.TRANSFER_PART,
                )
            ),
        )
    )
    if entry is None:
        return None
    manifest = entry.order.manifest
    if manifest.status is DownloadManifestStatus.VALID and datetime.now(
        timezone.utc
    ) >= to_utc(manifest.expires_at):
        manifest.status = DownloadManifestStatus.EXPIRED
    return entry
