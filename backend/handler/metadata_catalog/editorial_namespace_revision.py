"""Serialize the namespace revision used by safe publication snapshots."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.metadata_catalog_revision import CatalogEditorialNamespaceRevision


def _upsert(session: Session, namespace: str, *, increment: bool) -> None:
    table = CatalogEditorialNamespaceRevision.__table__
    dialect = session.get_bind().dialect.name
    if dialect in {"mysql", "mariadb"}:
        from sqlalchemy.dialects.mysql import insert

        statement = insert(table).values(namespace=namespace, revision=int(increment))
        statement = statement.on_duplicate_key_update(
            revision=table.c.revision + int(increment)
        )
    elif dialect in {"postgresql", "sqlite"}:
        if dialect == "postgresql":
            from sqlalchemy.dialects.postgresql import insert
        else:
            from sqlalchemy.dialects.sqlite import insert
        statement = insert(table).values(namespace=namespace, revision=int(increment))
        statement = statement.on_conflict_do_update(
            index_elements=[table.c.namespace],
            set_={"revision": table.c.revision + int(increment)},
        )
    else:
        raise ValueError("unsupported_catalog_revision_database")
    session.execute(statement)


def bump_namespace_revision(session: Session, namespace: str) -> None:
    """Increment within the same transaction as the source edit or review."""
    _upsert(session, namespace, increment=True)


def lock_namespace_revision(session: Session, namespace: str) -> int:
    """Read a token while preventing a concurrent source edit from committing."""
    _upsert(session, namespace, increment=False)
    value = session.scalar(
        select(CatalogEditorialNamespaceRevision.revision)
        .where(CatalogEditorialNamespaceRevision.namespace == namespace)
        .with_for_update()
    )
    assert value is not None
    return value


GLOBAL_PROJECTION_KEY = "!catalog-global"


def bump_global_projection_revision(session: Session) -> None:
    bump_namespace_revision(session, GLOBAL_PROJECTION_KEY)


def lock_global_projection_revision(session: Session) -> int:
    return lock_namespace_revision(session, GLOBAL_PROJECTION_KEY)
