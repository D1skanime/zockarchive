"""Lock logical identities before a ROM source or platform changes."""

from sqlalchemy import select

from handler.database.catalog_platform_fence import (
    lock_catalog_platforms,
    lock_catalog_storage_roots,
)
from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from handler.database.catalog_source_fence import (
    lock_catalog_sources,
    logical_source_identity,
    physical_source_identity,
)
from models.rom import Rom, RomSourceDirectoryIdentity
from utils.rom_source_key import rom_source_key

_IDENTITY_FIELDS = {"platform_id", "fs_path", "fs_name"}


def _source_only(data):
    # update_rom mutates one ROM under its ROM and source locks, even when a
    # source change carries ordinary metadata fields in the same update.
    from handler.metadata.learning.mutations import _METADATA_IDENTIFIER_FIELDS

    unmatch = all(
        field in data and data[field] is None for field in _METADATA_IDENTIFIER_FIELDS
    )
    return bool(_IDENTITY_FIELDS.intersection(data)) and not unmatch


def source_mutation_read_committed(func):
    """Configure an owned source mutation transaction before its first SQL."""

    def required(args, kwargs):
        data = kwargs.get("data", args[2] if len(args) > 2 else {})
        return bool(_IDENTITY_FIELDS.intersection(data))

    func._read_committed_when = required
    func._owned_writer_shared_when = lambda args, kwargs: _source_only(
        kwargs.get("data", args[2] if len(args) > 2 else {})
    )
    return func


def conversion_source_read_committed(func):
    """Configure the conversion transaction before it reads source ownership."""
    func._read_committed_when = lambda _args, _kwargs: True
    func._owned_writer_shared_when = lambda _args, _kwargs: True
    return func


def lock_source_mutation(session, rom_id, data):
    """Recheck the old identity and lock both old and proposed identities."""
    if not _IDENTITY_FIELDS.intersection(data):
        return
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede source mutation")
    statement = select(
        Rom.platform_id, Rom.fs_path, Rom.fs_name, Rom.fs_source_key
    ).where(Rom.id == rom_id)
    physical_statement = select(
        RomSourceDirectoryIdentity.storage_root_id,
        RomSourceDirectoryIdentity.device,
        RomSourceDirectoryIdentity.inode,
    ).where(RomSourceDirectoryIdentity.rom_id == rom_id)
    with session.no_autoflush:
        before = session.execute(statement).one_or_none()
        physical = session.execute(physical_statement).one_or_none()
        if before is None:
            return
        old_platform, path, name, old_key = before
        new_platform = data.get("platform_id", old_platform)
        scopes = {old_platform, new_platform}
        shared = _source_only(data) or bool(
            scopes & session.info.get("catalog_shared_platforms", set())
        )
        if set(lock_catalog_platforms(session, scopes, shared=shared)) != scopes:
            raise CatalogFenceUnavailable("Source platform is missing")
        if session.execute(statement).one_or_none() != before:
            raise CatalogFenceUnavailable("Source identity changed during locking")
        if physical is not None and not lock_catalog_storage_roots(
            session, (physical[0],), shared=shared
        ):
            raise CatalogFenceUnavailable("Source storage root is missing")
        new_key = rom_source_key(data.get("fs_path", path), data.get("fs_name", name))
        identities = [
            logical_source_identity(old_platform, old_key),
            logical_source_identity(new_platform, new_key),
        ]
        if physical is not None:
            identities.append(physical_source_identity(*physical))
        lock_catalog_sources(
            session,
            identities,
        )
        if (
            session.execute(statement).one_or_none() != before
            or session.execute(physical_statement).one_or_none() != physical
        ):
            raise CatalogFenceUnavailable("Source identity changed while waiting")
