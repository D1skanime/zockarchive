"""Short transactional lifecycle for reusable source-version evidence."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.filesystem.download_manifest_evidence import source_version_binding
from models.download_source_version import (
    DownloadSourceVersion,
    DownloadSourceVersionBlockDigest,
    DownloadSourceVersionStatus,
)
from models.rom import Rom, RomComponent, RomComponentManifestMember


def prepare_source_evidence(owner: Any, rom_id: int) -> None:
    """Claim, read and atomically publish without retaining a DB transaction."""
    claims = _claim_source_versions(rom_id)
    for version_id, token, rom, member in claims:
        filesystem = owner.filesystem_handler_for_rom(rom)
        try:
            capture = getattr(filesystem, "capture_download_source_version", None)
            evidence = (
                capture(rom, member)
                if capture is not None
                else filesystem.capture_download_manifest_member(
                    rom, member, "source-version"
                )
            )
        except Exception as error:
            _fail_source_version(version_id, token, str(error))
            raise ValueError("manifest source evidence preparation failed") from error
        _publish_source_version(version_id, token, evidence)
    if not _source_versions_ready(rom_id):
        raise ValueError("manifest source evidence is preparing")


@begin_session
def _claim_source_versions(
    rom_id: int, session: Session = None  # type: ignore
) -> list[tuple[str, str, Rom, RomComponentManifestMember]]:
    rom = session.scalar(select(Rom).where(Rom.id == rom_id))
    if rom is None:
        raise ValueError("manifest ROM is unavailable")
    members = list(
        session.scalars(
            select(RomComponentManifestMember)
            .join(RomComponent)
            .where(
                RomComponent.rom_id == rom_id,
                RomComponentManifestMember.missing_from_fs.is_(False),
            )
            .with_for_update(of=RomComponentManifestMember)
        )
    )
    claims = []
    for member in members:
        binding = source_version_binding(member)
        version = session.scalar(
            select(DownloadSourceVersion)
            .where(
                DownloadSourceVersion.manifest_member_id == member.id,
                DownloadSourceVersion.source_binding == binding,
            )
            .with_for_update(of=DownloadSourceVersion)
        )
        if version is None:
            token = str(uuid4())
            version = DownloadSourceVersion(
                manifest_member_id=member.id,
                source_binding=binding,
                size_bytes=member.size_bytes,
                source_sha256=member.sha256,
                status=DownloadSourceVersionStatus.PREPARING,
                claim_token=token,
            )
            session.add(version)
            session.flush()
            claims.append((version.id, token, rom, member))
        elif version.status is DownloadSourceVersionStatus.FAILED:
            version.status = DownloadSourceVersionStatus.PREPARING
            version.failure_reason = None
            version.prepared_bytes = 0
            version.claim_token = str(uuid4())
            claims.append((version.id, version.claim_token, rom, member))
    return claims


@begin_session
def _publish_source_version(
    version_id: str, token: str, evidence: Any, session: Session = None  # type: ignore
) -> None:
    version = session.scalar(
        select(DownloadSourceVersion)
        .where(
            DownloadSourceVersion.id == version_id,
            DownloadSourceVersion.status == DownloadSourceVersionStatus.PREPARING,
            DownloadSourceVersion.claim_token == token,
        )
        .with_for_update(of=DownloadSourceVersion)
    )
    if version is None:
        return
    if (
        evidence.size_bytes != version.size_bytes
        or evidence.sha256 != version.source_sha256
    ):
        version.status = DownloadSourceVersionStatus.FAILED
        version.failure_reason = "source changed during evidence preparation"
        version.claim_token = None
        return
    version.content_sha256 = evidence.sha256
    version.crc32 = evidence.crc32
    version.mtime_ns = evidence.mtime_ns
    version.device = evidence.device
    version.inode = evidence.inode
    version.immutable_generation = evidence.immutable_generation
    version.block_hash_algorithm = "sha256"
    version.block_hash_revision = "za-block-sha256-v1"
    version.block_size_bytes = 4 * 1024 * 1024
    version.prepared_bytes = evidence.size_bytes
    for block in evidence.block_digests:
        session.add(
            DownloadSourceVersionBlockDigest(
                source_version_id=version.id,
                ordinal=block.ordinal,
                byte_length=block.byte_length,
                sha256=block.sha256,
            )
        )
    version.status = DownloadSourceVersionStatus.READY
    version.failure_reason = None
    version.claim_token = None


@begin_session
def _fail_source_version(
    version_id: str, token: str, reason: str, session: Session = None  # type: ignore
) -> None:
    session.execute(
        update(DownloadSourceVersion)
        .where(
            DownloadSourceVersion.id == version_id,
            DownloadSourceVersion.status == DownloadSourceVersionStatus.PREPARING,
            DownloadSourceVersion.claim_token == token,
        )
        .values(
            status=DownloadSourceVersionStatus.FAILED,
            claim_token=None,
            failure_reason=reason[:255],
        )
    )


@begin_session
def _source_versions_ready(
    rom_id: int, session: Session = None  # type: ignore
) -> bool:
    rows = list(
        session.execute(
            select(DownloadSourceVersion, RomComponentManifestMember)
            .join(RomComponentManifestMember)
            .join(RomComponent)
            .where(RomComponent.rom_id == rom_id)
        )
    )
    statuses = [
        version.status
        for version, member in rows
        if version.source_binding == source_version_binding(member)
    ]
    return bool(statuses) and all(
        status is DownloadSourceVersionStatus.READY for status in statuses
    )
