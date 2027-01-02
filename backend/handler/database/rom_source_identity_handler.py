"""Locked persistence and lookup for descriptor-backed directory identities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select
from sqlalchemy.exc import MultipleResultsFound
from sqlalchemy.orm import lazyload

from decorators.database import begin_session
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.database.catalog_source_fence import (
    lock_catalog_sources,
    logical_source_identity,
    physical_source_identity,
)
from models.rom import Rom, RomSourceDirectoryIdentity
from utils.rom_source_key import rom_source_key

SourceIdentityState = Literal[
    "rebindable_missing",
    "active_variant",
    "historical_unproven",
    "ambiguous_or_absent",
]


@dataclass(frozen=True, slots=True)
class SourceDirectoryIdentity:
    """Trusted descriptor fact passed from the authorized mapped STAT seam."""

    storage_root_id: int
    device: int
    inode: int

    def __post_init__(self) -> None:
        if type(self.storage_root_id) is not int or self.storage_root_id < 1:
            raise ValueError("invalid_source_directory_identity")
        if any(
            type(value) is not int or value < 0 for value in (self.device, self.inode)
        ):
            raise ValueError("invalid_source_directory_identity")


@dataclass(frozen=True, slots=True)
class SourceIdentityOutcome:
    """A conservative recovery decision, with a ROM only for proven rebinds."""

    state: SourceIdentityState
    rom: Rom | None = None


def _identity_query(identity: SourceDirectoryIdentity):
    return (
        select(RomSourceDirectoryIdentity)
        .where(
            RomSourceDirectoryIdentity.storage_root_id == identity.storage_root_id,
            RomSourceDirectoryIdentity.device == identity.device,
            RomSourceDirectoryIdentity.inode == identity.inode,
        )
        .with_for_update(of=RomSourceDirectoryIdentity)
    )


def _source_read_committed(func):
    """Configure an owned identity transaction before its first SQL statement."""
    func._read_committed_when = lambda args, kwargs: True
    func._owned_writer_shared_when = lambda args, kwargs: True
    return func


def _lock_source_owner(session, rom_id: int, identity, destination=None) -> Rom | None:
    """Lock the platform and shared root before the source owner ROM."""
    from handler.database.catalog_platform_fence import (
        lock_catalog_platforms,
        lock_catalog_storage_roots,
    )

    with session.no_autoflush:
        candidate = session.execute(
            select(Rom.platform_id, Rom.fs_source_key).where(Rom.id == rom_id)
        ).one_or_none()
        if candidate is None:
            return None
        platform_id, old_key = candidate
        if not lock_catalog_platforms(session, (platform_id,), shared=True):
            raise CatalogFenceUnavailable("Source platform is missing")
        if not lock_catalog_storage_roots(
            session, (identity.storage_root_id,), shared=True
        ):
            raise CatalogFenceUnavailable("Source storage root is missing")
        identities = [
            physical_source_identity(
                identity.storage_root_id, identity.device, identity.inode
            ),
            logical_source_identity(platform_id, old_key),
        ]
        if destination is not None:
            identities.append(
                logical_source_identity(platform_id, rom_source_key(*destination))
            )
        lock_catalog_sources(session, identities)
        owner = session.scalar(
            select(Rom)
            .where(Rom.id == rom_id)
            .options(lazyload("*"))
            .with_for_update(of=Rom)
            .execution_options(populate_existing=True)
        )
        if owner is None or (owner.platform_id, owner.fs_source_key) != candidate:
            raise CatalogFenceUnavailable(
                "Source owner platform changed during locking"
            )
        return owner


def _outcome(record: RomSourceDirectoryIdentity | None) -> SourceIdentityOutcome:
    if record is None:
        return SourceIdentityOutcome("historical_unproven")
    rom = record.rom
    if rom.missing_from_fs:
        return SourceIdentityOutcome("rebindable_missing", rom)
    return SourceIdentityOutcome("active_variant")


@begin_session
def resolve_rebindable_missing(
    identity: SourceDirectoryIdentity | None, *, session=None
) -> SourceIdentityOutcome:
    """Find one locked missing owner, never infer one when proof is unavailable."""
    if identity is None:
        return SourceIdentityOutcome("ambiguous_or_absent")
    try:
        record = session.scalar(_identity_query(identity))
    except MultipleResultsFound:
        return SourceIdentityOutcome("ambiguous_or_absent")
    return _outcome(record)


@begin_session
@_source_read_committed
def rebind_missing_source_identity(
    identity: SourceDirectoryIdentity | None,
    *,
    fs_name: str,
    fs_path: str,
    session=None,
) -> Rom | None:
    """Move one still-missing descriptor owner in the identity lock transaction."""
    if identity is None:
        return None
    from handler.scan_folder_write_guard import check_folder_write

    check_folder_write(session)
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede source identity locks")
    with session.no_autoflush:
        candidate = session.scalar(
            select(RomSourceDirectoryIdentity.rom_id).where(
                RomSourceDirectoryIdentity.storage_root_id == identity.storage_root_id,
                RomSourceDirectoryIdentity.device == identity.device,
                RomSourceDirectoryIdentity.inode == identity.inode,
            )
        )
        if candidate is None:
            from handler.database.catalog_platform_fence import (
                lock_catalog_storage_roots,
            )

            if not lock_catalog_storage_roots(
                session, (identity.storage_root_id,), shared=True
            ):
                raise CatalogFenceUnavailable("Source storage root is missing")
            lock_catalog_sources(
                session,
                [
                    physical_source_identity(
                        identity.storage_root_id, identity.device, identity.inode
                    )
                ],
            )
            if session.scalar(_identity_query(identity)) is not None:
                raise CatalogFenceUnavailable("Source owner changed during locking")
            return None
        owner = _lock_source_owner(session, candidate, identity, (fs_path, fs_name))
        try:
            record = session.scalar(
                _identity_query(identity).execution_options(populate_existing=True)
            )
        except MultipleResultsFound:
            return None
    if (
        owner is None
        or not owner.missing_from_fs
        or record is None
        or record.rom_id != candidate
        or (record.storage_root_id, record.device, record.inode)
        != (identity.storage_root_id, identity.device, identity.inode)
    ):
        return None

    from handler.database import db_rom_handler

    return db_rom_handler.update_rom(
        owner.id,
        {"fs_name": fs_name, "fs_path": fs_path, "missing_from_fs": False},
        session=session,
    )


@begin_session
@_source_read_committed
def persist_completed_identity(
    rom_id: int,
    identity: SourceDirectoryIdentity | None,
    *,
    session=None,
) -> SourceIdentityOutcome:
    """Persist proof for a completed current ROM without replacing any owner."""
    if identity is None:
        return SourceIdentityOutcome("ambiguous_or_absent")

    from handler.scan_folder_write_guard import check_folder_write

    check_folder_write(session)
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede source identity locks")
    current = _lock_source_owner(session, rom_id, identity)
    if current is None or current.missing_from_fs:
        return SourceIdentityOutcome("ambiguous_or_absent")

    existing = session.scalar(
        select(RomSourceDirectoryIdentity)
        .where(RomSourceDirectoryIdentity.rom_id == rom_id)
        .with_for_update(of=RomSourceDirectoryIdentity)
    )
    if existing is not None:
        if (
            existing.storage_root_id,
            existing.device,
            existing.inode,
        ) == (identity.storage_root_id, identity.device, identity.inode):
            return SourceIdentityOutcome("active_variant")
        return SourceIdentityOutcome("ambiguous_or_absent")

    try:
        owner = session.scalar(_identity_query(identity))
    except MultipleResultsFound:
        return SourceIdentityOutcome("ambiguous_or_absent")
    if owner is not None:
        return _outcome(owner)

    session.add(
        RomSourceDirectoryIdentity(
            rom_id=rom_id,
            storage_root_id=identity.storage_root_id,
            device=identity.device,
            inode=identity.inode,
        )
    )
    session.flush()
    return SourceIdentityOutcome("active_variant")
