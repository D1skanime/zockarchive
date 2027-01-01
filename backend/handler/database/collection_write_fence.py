"""Serialize membership changes with catalog owner transactions."""

from collections.abc import Iterable
from functools import wraps
from inspect import signature

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.collection import Collection, CollectionRom

from .catalog_rom_fence import CatalogFenceUnavailable, lock_catalog_writer_roms


class CollectionMembershipChanged(CatalogFenceUnavailable):
    """The membership changed before all owners were locked."""


def retry_collection_conflict(func):
    """Restart only a handler-owned transaction after an owner-set race."""
    parameters = signature(func)

    @wraps(func)
    def wrapper(*args, **kwargs):
        if (
            parameters.bind_partial(*args, **kwargs).arguments.get("session")
            is not None
        ):
            return func(*args, **kwargs)
        for attempt in range(3):
            try:
                return func(*args, **kwargs)
            except CollectionMembershipChanged:
                if attempt == 2:
                    raise
        raise AssertionError("unreachable")

    return wrapper


def lock_collection_membership(
    session: Session, collection_id: int, requested_ids: Iterable[int] = ()
) -> tuple[set[int], set[int]]:
    """Lock candidate owners before the collection and validate membership."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Collection membership requires a clean session")
    with session.no_autoflush:
        members = select(CollectionRom.rom_id).where(
            CollectionRom.collection_id == collection_id
        )
        previous = set(session.scalars(members))
        locked = set(lock_catalog_writer_roms(session, previous | set(requested_ids)))
        collection = session.scalar(
            select(Collection.id)
            .where(Collection.id == collection_id)
            .with_for_update()
        )
        current = set(session.scalars(members.with_for_update()))
        if current != previous:
            raise CollectionMembershipChanged(
                "Collection membership changed; retry transaction"
            )
        if collection is None and current:
            raise CatalogFenceUnavailable(
                "Collection ownership changed; retry transaction"
            )
        return current, locked


def lock_new_collection_members(session: Session, requested_ids: Iterable[int]) -> None:
    """Serialize inserts before an unsaved collection obtains an ID."""
    if session.new or session.dirty or session.deleted:
        raise CatalogFenceUnavailable("Collection membership requires a clean session")
    lock_catalog_writer_roms(session, requested_ids)
