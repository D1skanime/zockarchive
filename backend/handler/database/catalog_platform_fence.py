"""Transaction-owned platform scope for catalog membership changes."""

from collections.abc import Iterable

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from handler.database.catalog_rom_fence import CatalogFenceUnavailable
from models.platform import Platform
from models.rom import Rom
from models.storage import StorageRoot


def lock_catalog_platforms(
    session: Session, platform_ids: Iterable[int], *, shared: bool = False
) -> tuple[int, ...]:
    """Lock scopes in order, with shared locks conflicting with existing writers."""
    ids = tuple(set(platform_ids))
    if any(type(platform_id) is not int or platform_id <= 0 for platform_id in ids):
        raise CatalogFenceUnavailable("Invalid platform scope")
    ids = tuple(sorted(ids))
    held = session.info.get("catalog_locked_platforms", set())
    shared_held = session.info.get("catalog_shared_platforms", set())
    if not shared and shared_held.intersection(ids):
        raise CatalogFenceUnavailable("Platform scope cannot upgrade a shared lock")
    new_ids = set(ids) - held
    if new_ids and session.in_nested_transaction():
        raise CatalogFenceUnavailable("Platform scope cannot start in a savepoint")
    if new_ids and (
        session.info.get("catalog_locked_storage_roots")
        or session.info.get("catalog_locked_sources")
        or (held and min(new_ids) < max(held))
    ):
        raise CatalogFenceUnavailable("Platform scope acquired out of order")
    found = []
    with session.no_autoflush:
        for platform_id in ids:
            if (
                session.scalar(
                    select(Platform.id)
                    .where(Platform.id == platform_id)
                    .with_for_update(read=shared)
                )
                is not None
            ):
                found.append(platform_id)
    if found:
        session.info.setdefault("catalog_locked_platforms", set()).update(found)
        if shared:
            session.info.setdefault("catalog_shared_platforms", set()).update(
                new_ids.intersection(found)
            )
        if not session.info.get("catalog_platform_listener"):
            event.listen(session, "after_transaction_end", _release_platform_scope)
            session.info["catalog_platform_listener"] = True
    return tuple(found)


def _release_platform_scope(session, transaction):
    if transaction.parent is None:
        session.info.pop("catalog_locked_platforms", None)
        session.info.pop("catalog_shared_platforms", None)
        session.info.pop("catalog_locked_storage_roots", None)
        session.info.pop("catalog_shared_storage_roots", None)


def lock_catalog_storage_roots(
    session: Session, root_ids: Iterable[int], *, shared: bool = False
) -> tuple[int, ...]:
    """Lock storage identity scopes after platforms and before ROM rows."""
    ids = tuple(set(root_ids))
    if any(type(root_id) is not int or root_id <= 0 for root_id in ids):
        raise CatalogFenceUnavailable("Invalid storage root scope")
    ids = tuple(sorted(ids))
    held = session.info.get("catalog_locked_storage_roots", set())
    shared_held = session.info.get("catalog_shared_storage_roots", set())
    if not shared and shared_held.intersection(ids):
        raise CatalogFenceUnavailable("Storage root cannot upgrade a shared lock")
    new_ids = set(ids) - held
    if new_ids and session.in_nested_transaction():
        raise CatalogFenceUnavailable("Storage root scope cannot start in a savepoint")
    if new_ids and (
        session.info.get("catalog_locked_sources")
        or (held and min(new_ids) < max(held))
    ):
        raise CatalogFenceUnavailable("Storage root scope acquired out of order")
    found = []
    with session.no_autoflush:
        for root_id in ids:
            if (
                session.scalar(
                    select(StorageRoot.id)
                    .where(StorageRoot.id == root_id)
                    .with_for_update(read=shared)
                )
                is not None
            ):
                found.append(root_id)
    if found:
        session.info.setdefault("catalog_locked_storage_roots", set()).update(found)
        if shared:
            session.info.setdefault("catalog_shared_storage_roots", set()).update(
                new_ids.intersection(found)
            )
        if not session.info.get("catalog_platform_listener"):
            event.listen(session, "after_transaction_end", _release_platform_scope)
            session.info["catalog_platform_listener"] = True
    return tuple(found)


def lock_catalog_rom_platform(
    session: Session, rom_id: int, new_platform_ids: Iterable[int] = ()
) -> int | None:
    """Lock candidate and proposed scopes, then ROM, and recheck membership."""
    statement = select(Rom.platform_id).where(Rom.id == rom_id)
    with session.no_autoflush:
        before = session.scalar(statement)
        ids = (*new_platform_ids, *((before,) if before is not None else ()))
        dirty_rom = any(
            isinstance(row, Rom) and row.id == rom_id
            for row in session.dirty.union(session.deleted)
        )
        held = session.info.get("catalog_locked_platforms", set())
        if dirty_rom or (
            (session.new or session.dirty or session.deleted)
            and not set(ids).issubset(held)
        ):
            raise CatalogFenceUnavailable(
                "Pending changes precede platform scope locks"
            )
        shared = set(ids).issubset(session.info.get("catalog_shared_platforms", set()))
        lock_catalog_platforms(session, ids, shared=shared)
        current = session.scalar(statement.with_for_update())
        if current != before:
            raise CatalogFenceUnavailable("ROM platform changed during locking")
    return current


def lock_catalog_roms_platforms(
    session: Session, rom_ids: Iterable[int], new_platform_ids: Iterable[int] = ()
) -> dict[int, int]:
    """Lock platform scopes, then ROMs in order and recheck their membership."""
    ids = tuple(set(rom_ids))
    if any(type(rom_id) is not int or rom_id <= 0 for rom_id in ids):
        raise CatalogFenceUnavailable("Invalid ROM owner")
    ids = tuple(sorted(ids))
    with session.no_autoflush:
        before = dict(
            session.execute(
                select(Rom.id, Rom.platform_id).where(Rom.id.in_(ids))
            ).all()
        )
        platforms = set(before.values()) | set(new_platform_ids)
        held = session.info.get("catalog_locked_platforms", set())
        dirty_rom = any(
            isinstance(row, Rom) and row.id in ids
            for row in session.dirty.union(session.deleted)
        )
        if dirty_rom or (
            (session.new or session.dirty or session.deleted)
            and not platforms.issubset(held)
        ):
            raise CatalogFenceUnavailable(
                "Pending changes precede platform scope locks"
            )
        shared = platforms.issubset(session.info.get("catalog_shared_platforms", set()))
        lock_catalog_platforms(session, platforms, shared=shared)
        after = {}
        for rom_id in ids:
            platform_id = session.scalar(
                select(Rom.platform_id).where(Rom.id == rom_id).with_for_update()
            )
            if platform_id is not None:
                after[rom_id] = platform_id
        if after != before:
            raise CatalogFenceUnavailable("ROM platform changed during locking")
        return after
