"""Transaction-owned locks for logical and physical catalog source identities.

All cooperating writers must acquire the same identities before reading current
ownership or locking ROM rows. Lock rows are retained so an absent ROM has the
same serialization point as an existing one.
"""

import hashlib
import json
import re
from collections.abc import Iterable

from sqlalchemy import event, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from models.catalog_source_lock import catalog_source_locks as _locks


class CatalogSourceConflict(CatalogFenceUnavailable):
    """The requested logical source is already owned by another ROM."""


def is_logical_source_conflict(error: IntegrityError) -> bool:
    """Recognize only the ROM logical-source uniqueness constraint."""
    original = error.orig
    diagnostic = getattr(original, "diag", None)
    if getattr(diagnostic, "constraint_name", None) == "uq_roms_platform_source_key":
        return (
            getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
        ) == "23505"
    args: tuple = getattr(original, "args", ())
    return (
        len(args) >= 2
        and args[0] == 1062
        and bool(
            re.search(
                r"for key ['`\"](?:[^'`\"]+\.)?uq_roms_platform_source_key['`\"]",
                str(args[1]),
            )
        )
    )


def source_insert_read_committed(func):
    """Configure an owned insert transaction before its first SQL statement."""

    def is_insert(args, kwargs):
        rom = kwargs.get("rom", args[1] if len(args) > 1 else None)
        return rom is not None and rom.id is None

    def is_plain_insert(args, kwargs):
        from sqlalchemy import inspect
        from sqlalchemy.orm.attributes import NO_VALUE

        if not is_insert(args, kwargs):
            return False
        rom = kwargs.get("rom", args[1] if len(args) > 1 else None)
        state = inspect(rom)
        return all(
            state.attrs[relationship.key].loaded_value is NO_VALUE
            for relationship in state.mapper.relationships
        )

    func._read_committed_when = is_insert
    func._owned_writer_shared_when = is_plain_insert
    return func


def logical_source_identity(platform_id: int, source_key: str) -> str:
    """Return the canonical identity for a platform and derived source key."""
    if type(platform_id) is not int or platform_id < 1:
        raise CatalogFenceUnavailable("Invalid source platform")
    if (
        not isinstance(source_key, str)
        or len(source_key) != 64
        or any(char not in "0123456789abcdef" for char in source_key)
    ):
        raise CatalogFenceUnavailable("Invalid source key")
    return _digest(("logical", platform_id, source_key))


def physical_source_identity(root_id: int, device: int, inode: int) -> str:
    """Return the canonical identity for a descriptor-backed directory."""
    if (
        type(root_id) is not int
        or root_id < 1
        or any(type(value) is not int or value < 0 for value in (device, inode))
    ):
        raise CatalogFenceUnavailable("Invalid physical source identity")
    return _digest(("physical", root_id, device, inode))


def _digest(identity: tuple) -> str:
    encoded = json.dumps(identity, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def lock_catalog_sources(
    session: Session, identities: Iterable[str]
) -> tuple[str, ...]:
    """Lock sorted identity digests until commit or rollback, including absent rows.

    The transaction must use READ COMMITTED and acquire all source identities
    before ROM locks. Additional identities may only extend the sorted order.
    A failed transaction must be rolled back before retrying the whole operation.
    """
    keys = tuple(sorted(set(identities)))
    if not keys or any(
        not isinstance(key, str)
        or len(key) != 64
        or any(char not in "0123456789abcdef" for char in key)
        for key in keys
    ):
        raise CatalogFenceUnavailable("Invalid source lock identity")
    if (
        not session.in_transaction()
        or session.in_nested_transaction()
        or session.new
        or session.dirty
        or session.deleted
    ):
        raise CatalogFenceUnavailable("A clean outer transaction is required")
    held = session.info.get("catalog_locked_sources", set())
    new = set(keys) - held
    if new and held and min(new) < max(held):
        raise CatalogFenceUnavailable("Source identities acquired out of order")
    connection = session.connection()
    dialect = connection.dialect
    version = dialect.server_version_info or ()
    if dialect.name == "postgresql":
        minimum = (9, 5)
        insert = postgres_insert
    elif dialect.name == "mysql" or dialect.name == "mariadb":
        minimum = (
            (10, 3)
            if getattr(dialect, "is_mariadb", False) or dialect.name == "mariadb"
            else (8, 0)
        )
        insert = mysql_insert
    else:
        raise CatalogFenceUnavailable("Database dialect has no verified source fence")
    if version < minimum or connection.get_isolation_level() != "READ COMMITTED":
        raise CatalogFenceUnavailable("Unsupported database version or isolation level")
    with session.no_autoflush:
        for key in sorted(new):
            statement = insert(_locks).values(identity_digest=key)
            if dialect.name == "postgresql":
                statement = statement.on_conflict_do_nothing(
                    index_elements=["identity_digest"]
                )
            else:
                statement = statement.on_duplicate_key_update(identity_digest=key)
            session.execute(statement)
            session.execute(
                select(_locks.c.identity_digest)
                .where(_locks.c.identity_digest == key)
                .with_for_update()
            ).scalar_one()
    session.info.setdefault("catalog_locked_sources", set()).update(keys)
    if not session.info.get("catalog_source_listener"):
        event.listen(session, "after_transaction_end", _release_source_scope)
        session.info["catalog_source_listener"] = True
    return keys


def _release_source_scope(session, transaction):
    if transaction.parent is None:
        session.info.pop("catalog_locked_sources", None)
