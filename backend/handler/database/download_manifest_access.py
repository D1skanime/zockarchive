"""Focused manifest lookup helpers used by protected download endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from models.download_manifest import (
    DownloadManifest,
    DownloadManifestComponent,
    DownloadManifestMember,
    DownloadManifestStatus,
)
from models.rom import RomComponent
from utils.datetime import to_utc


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
