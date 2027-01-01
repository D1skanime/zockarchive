"""Short transactional lifecycle for reusable source-version evidence."""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.database.catalog_rom_fence import (
    CatalogFenceUnavailable,
    lock_catalog_writer_roms,
)
from handler.filesystem.download_manifest_evidence import source_version_binding
from models.base import utc_now
from models.download_source_version import (
    DownloadSourceVersion,
    DownloadSourceVersionBlockDigest,
    DownloadSourceVersionStatus,
)
from models.rom import Rom, RomComponent, RomComponentKind, RomComponentManifestMember

PREPARATION_LEASE = timedelta(minutes=15)


def _lock_version_owner(session: Session, version_id: str) -> bool:
    """Lock the ROM before the source version and recheck its owner chain."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede source-version locks")
    owner_query = (
        select(RomComponent.rom_id)
        .select_from(DownloadSourceVersion)
        .join(RomComponentManifestMember)
        .join(RomComponent)
        .where(DownloadSourceVersion.id == version_id)
    )
    with session.no_autoflush:
        owner = session.scalar(owner_query)
        if owner is None:
            return False
        if owner not in lock_catalog_writer_roms(session, [owner]):
            raise CatalogFenceUnavailable("Source-version ROM is missing")
        current = session.scalar(owner_query.with_for_update())
        if current != owner:
            raise CatalogFenceUnavailable("Source-version owner changed during locking")
        return True


def prepare_source_evidence(owner: Any, rom_id: int) -> None:
    """Prepare missing evidence after an authorized inventory reconciliation.

    This lifecycle deliberately reads only members with no ready version for
    their current scanner binding.  It is not a fallback for a manifest request:
    opening a download must report pending evidence instead of starting a full
    library read.
    """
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


def prepare_scanned_source_evidence(owner: Any, rom_id: int) -> None:
    """Best-effort scan follow-up which never turns concurrent work into failure."""
    try:
        prepare_source_evidence(owner, rom_id)
    except ValueError as error:
        # A scan may have raced a replacement or another authorized scan.  The
        # current manifest binding remains unavailable until a later scan has
        # captured it, while existing ready versions continue to be reusable.
        if str(error) != "manifest source evidence preparation failed":
            raise


@begin_session
def _claim_source_versions(
    rom_id: int, session: Session = None  # type: ignore
) -> list[tuple[str, str, Rom, RomComponentManifestMember]]:
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede source-version locks")
    if rom_id not in lock_catalog_writer_roms(session, [rom_id]):
        raise ValueError("manifest ROM is unavailable")
    rom = session.scalar(
        select(Rom)
        .where(Rom.id == rom_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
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
            .execution_options(populate_existing=True)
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
            .execution_options(populate_existing=True)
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
        elif version.status is DownloadSourceVersionStatus.FAILED or (
            version.status is DownloadSourceVersionStatus.PREPARING
            and version.updated_at <= utc_now() - PREPARATION_LEASE
        ):
            # An interrupted worker leaves a claim behind. Its lease expires
            # before another scanner-owned follow-up captures the same source.
            version.status = DownloadSourceVersionStatus.PREPARING
            version.failure_reason = None
            version.prepared_bytes = 0
            version.claim_token = str(uuid4())
            claims.append((version.id, version.claim_token, rom, member))
    return claims


@begin_session
def reusable_folder_member_hashes(
    rom_id: int, observations, session: Session = None  # type: ignore
) -> dict[str, str]:
    """Return hashes only for folder members proven unchanged by saved identity.

    The inventory comparison still guards the scan transaction.  This lookup
    merely avoids another complete content read for a member whose saved source
    version has the same size, timestamp, device and inode as the fresh scan.
    """
    observed = {
        entry.relative_path: entry
        for entry in observations
        if entry.kind == "file" and entry.relative_path
    }
    if not observed:
        return {}
    rows = session.execute(
        select(DownloadSourceVersion, RomComponentManifestMember)
        .select_from(DownloadSourceVersion)
        .join(
            RomComponentManifestMember,
            DownloadSourceVersion.manifest_member_id == RomComponentManifestMember.id,
        )
        .join(RomComponent, RomComponentManifestMember.component_id == RomComponent.id)
        .where(
            RomComponent.rom_id == rom_id,
            RomComponent.kind == RomComponentKind.FOLDER,
            RomComponentManifestMember.missing_from_fs.is_(False),
            DownloadSourceVersion.status == DownloadSourceVersionStatus.READY,
        )
    )
    reusable: dict[str, str] = {}
    for version, member in rows:
        entry = observed.get(member.relative_path)
        if entry is None:
            continue
        if (
            version.size_bytes == entry.size
            and version.mtime_ns == entry.mtime_ns
            and version.device == entry.device
            and version.inode == entry.inode
            and version.source_sha256 == member.sha256
        ):
            reusable[member.relative_path] = member.sha256
    return reusable


@begin_session
def reusable_component_member_hashes(
    rom_id: int, observations, session: Session = None  # type: ignore
) -> dict[tuple[str, str], str]:
    """Reuse component hashes only when the recorded source identity still fits."""
    observed = {
        entry.relative_path: entry
        for entry in observations
        if entry.kind == "file" and entry.relative_path
    }
    if not observed:
        return {}
    rows = session.execute(
        select(DownloadSourceVersion, RomComponentManifestMember, RomComponent)
        .select_from(DownloadSourceVersion)
        .join(
            RomComponentManifestMember,
            DownloadSourceVersion.manifest_member_id == RomComponentManifestMember.id,
        )
        .join(RomComponent, RomComponentManifestMember.component_id == RomComponent.id)
        .where(
            RomComponent.rom_id == rom_id,
            RomComponentManifestMember.missing_from_fs.is_(False),
            DownloadSourceVersion.status == DownloadSourceVersionStatus.READY,
        )
    )
    reusable: dict[tuple[str, str], str] = {}
    for version, member, component in rows:
        entry = observed.get(member.relative_path)
        if entry is None:
            continue
        if (
            version.size_bytes == entry.size
            and version.mtime_ns == entry.mtime_ns
            and version.device == entry.device
            and version.inode == entry.inode
            and version.source_sha256 == member.sha256
        ):
            reusable[(component.relative_path, member.relative_path)] = member.sha256
    return reusable


@begin_session
def _publish_source_version(
    version_id: str, token: str, evidence: Any, session: Session = None  # type: ignore
) -> None:
    if not _lock_version_owner(session, version_id):
        return
    version = session.scalar(
        select(DownloadSourceVersion)
        .where(
            DownloadSourceVersion.id == version_id,
            DownloadSourceVersion.status == DownloadSourceVersionStatus.PREPARING,
            DownloadSourceVersion.claim_token == token,
        )
        .with_for_update(of=DownloadSourceVersion)
        .execution_options(populate_existing=True)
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
    if not _lock_version_owner(session, version_id):
        return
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
