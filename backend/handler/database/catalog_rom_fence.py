"""Transaction-owned ROM locks for cooperating catalog writers.

This primitive does not establish correction safety: callers must resolve and
revalidate every indirect owner and all writers must use the same fence.
"""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.rom import Rom


class CatalogFenceUnavailable(RuntimeError):
    """The transaction cannot provide the requested catalog fence."""


def lock_catalog_roms(session: Session, rom_ids: Iterable[int]) -> tuple[int, ...]:
    """Lock existing owners in ascending order until transaction completion.

    Use a fresh READ COMMITTED transaction. NOWAIT conflicts require rollback;
    an operation may retry only as a bounded restart of the entire transaction.
    No ORM mutations may be pending before the locks are taken.
    """
    ids = tuple(sorted(set(rom_ids)))
    if not ids or any(not isinstance(rom_id, int) or rom_id <= 0 for rom_id in ids):
        raise CatalogFenceUnavailable("Expected nonempty positive ROM owner IDs")
    if not session.in_transaction() or session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable(
            "An active transaction without pending changes is required"
        )

    connection = session.connection()
    dialect = connection.dialect
    version = dialect.server_version_info or ()
    minimum = (9, 5) if dialect.name == "postgresql" else (8, 0)
    if dialect.name == "mariadb" or getattr(dialect, "is_mariadb", False):
        minimum = (10, 3)
    elif dialect.name not in {"postgresql", "mysql"}:
        raise CatalogFenceUnavailable(
            "Database dialect has no verified locking contract"
        )
    if version < minimum or connection.get_isolation_level() != "READ COMMITTED":
        raise CatalogFenceUnavailable("Unsupported database version or isolation level")

    # Individual ordered statements avoid relying on optimizer lock order.
    with session.no_autoflush:
        for rom_id in ids:
            found = session.scalar(
                select(Rom.id).where(Rom.id == rom_id).with_for_update(nowait=True)
            )
            if found is None:
                raise CatalogFenceUnavailable(f"ROM owner {rom_id} does not exist")
    return ids


def require_catalog_correction_fence_coverage() -> None:
    """Reject correction until all relevant writers and evidence are covered."""
    raise CatalogFenceUnavailable("Catalog correction fence coverage is incomplete")


def lock_catalog_relation_owners(
    session: Session,
    *,
    relation_table,
    key_column,
    owner_columns,
    relation_key: int,
    new_owner_ids: Iterable[int] = (),
) -> tuple[int, ...]:
    """Resolve a direct relation, lock its owners, and recheck its current row.

    Every participating owner column must be supplied, including both sibling
    endpoints. Indirect chains and nullable owners need a domain-specific
    resolver and cannot be inferred by this helper.
    """
    columns = tuple(owner_columns)
    if (
        not columns
        or key_column.table is not relation_table
        or any(column.table is not relation_table for column in columns)
    ):
        raise CatalogFenceUnavailable("Relation owner columns must belong to one table")
    if not session.in_transaction() or session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable(
            "An active transaction without pending changes is required"
        )
    statement = select(*columns).where(key_column == relation_key)
    with session.no_autoflush:
        before = session.execute(statement).one_or_none()
        if before is None or any(owner is None for owner in before):
            raise CatalogFenceUnavailable("Relation ownership is missing or ambiguous")
        locked = lock_catalog_roms(session, (*before, *new_owner_ids))
        after = session.execute(statement.with_for_update(nowait=True)).one_or_none()
        if after != before:
            raise CatalogFenceUnavailable(
                "Relation ownership changed while acquiring the fence"
            )
    return locked


def lock_catalog_writer_rom(session: Session, rom_id: int) -> None:
    """Serialize a single-owner writer with a catalog transaction.

    Unlike the correction evidence fence, existing writers keep their session
    isolation and blocking semantics. A missing owner retains existing behavior.
    Call before reading related rows; transaction completion releases the lock.
    """
    with session.no_autoflush:
        session.scalar(select(Rom.id).where(Rom.id == rom_id).with_for_update())


def lock_catalog_writer_roms(
    session: Session, rom_ids: Iterable[int]
) -> tuple[int, ...]:
    """Lock existing owners in ascending order without changing isolation.

    This blocking writer lock is not a substitute for current evidence reads.
    Callers must acquire any scan and mapping locks before invoking it.
    """
    ids = tuple(sorted(set(rom_ids)))
    if any(type(rom_id) is not int or rom_id <= 0 for rom_id in ids):
        raise CatalogFenceUnavailable("Invalid ROM owner")
    found = []
    with session.no_autoflush:
        for rom_id in ids:
            if (
                session.scalar(select(Rom.id).where(Rom.id == rom_id).with_for_update())
                is not None
            ):
                found.append(rom_id)
    return tuple(found)


def lock_catalog_writer_relation(
    session: Session,
    *,
    relation_table,
    key_column,
    owner_column,
    relation_key: int,
    new_owner_ids: Iterable[int] = (),
) -> int | None:
    """Lock old and proposed owners, then recheck the current relation row.

    A changed owner aborts the caller's transaction, which must be restarted
    from its owning boundary. Missing rows retain normal writer behavior.
    """
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Pending changes precede owner locks")
    if (
        key_column.table is not relation_table
        or owner_column.table is not relation_table
    ):
        raise CatalogFenceUnavailable("Invalid relation columns")
    statement = select(owner_column).where(key_column == relation_key)
    with session.no_autoflush:
        before = session.scalar(statement)
        ids = (*new_owner_ids, *((before,) if before is not None else ()))
        lock_catalog_writer_roms(session, ids)
        current = session.scalar(statement.with_for_update())
        if current != before:
            raise CatalogFenceUnavailable("Relation owner changed during locking")
    return current
