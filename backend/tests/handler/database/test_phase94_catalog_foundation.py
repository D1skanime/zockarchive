"""Regression coverage for the approved, non-destructive catalog foundation."""

from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from handler.database import catalog_visibility, collection_write_fence, rom_user_fence
from handler.database.catalog_rom_fence import CatalogFenceUnavailable


def clean_session():
    session = MagicMock()
    session.new = session.dirty = session.deleted = set()
    session.no_autoflush = nullcontext()
    return session


def rows(*items):
    result = MagicMock()
    result.all.return_value = list(items)
    return result


def sibling_session(siblings_before, siblings_after):
    session = clean_session()
    session.connection.return_value.get_isolation_level.return_value = "READ COMMITTED"
    owner = SimpleNamespace(rom_id=1, user_id=9)
    owner_result = MagicMock()
    owner_result.one_or_none.return_value = owner
    session.execute.side_effect = [
        owner_result,
        rows((1, 7)),
        rows((1, 7)),
        owner_result,
        rows((1, 7)),
    ]
    session.scalars.side_effect = [rows(*siblings_before), rows(*siblings_after)]
    return session


def test_main_sibling_locks_platform_then_all_roms_and_rechecks(monkeypatch):
    session = sibling_session([2], [2])
    order = []

    def lock_platforms(session, ids):
        order.append(("platform", set(ids)))
        return (7,)

    def lock_roms(session, ids):
        order.append(("rom", set(ids)))
        return (1, 2)

    monkeypatch.setattr(rom_user_fence, "lock_catalog_platforms", lock_platforms)
    monkeypatch.setattr(rom_user_fence, "lock_catalog_writer_roms", lock_roms)

    assert rom_user_fence.lock_main_sibling_update(session, 10, {}) == (9, {2})
    assert order == [("platform", {7}), ("rom", {1, 2})]
    assert session.scalars.call_args_list[1].args[0]._for_update_arg is not None


def test_main_sibling_rejects_membership_changed_during_locking(monkeypatch):
    session = sibling_session([2], [2, 3])
    monkeypatch.setattr(rom_user_fence, "lock_catalog_platforms", lambda s, ids: (7,))
    monkeypatch.setattr(
        rom_user_fence, "lock_catalog_writer_roms", lambda s, ids: (1, 2)
    )

    with pytest.raises(CatalogFenceUnavailable, match="Sibling membership changed"):
        rom_user_fence.lock_main_sibling_update(session, 10, {"is_main_sibling": True})
    assert session.execute.call_count == 3
    session.flush.assert_not_called()


def test_main_sibling_rejects_wrong_isolation_before_reading():
    session = clean_session()
    session.connection.return_value.get_isolation_level.return_value = "REPEATABLE READ"
    with pytest.raises(CatalogFenceUnavailable, match="READ COMMITTED"):
        rom_user_fence.lock_main_sibling_update(session, 10, {})
    session.execute.assert_not_called()


def test_collection_membership_detects_racing_changes(monkeypatch):
    session = clean_session()
    session.scalars.side_effect = [iter([1]), iter([1, 2])]
    session.scalar.return_value = 5
    locked = []

    def lock_roms(session, ids):
        locked.append(set(ids))
        return ids

    monkeypatch.setattr(collection_write_fence, "lock_catalog_writer_roms", lock_roms)
    with pytest.raises(collection_write_fence.CollectionMembershipChanged):
        collection_write_fence.lock_collection_membership(session, 5, [3])
    assert locked == [{1, 3}]
    assert session.scalars.call_args_list[1].args[0]._for_update_arg is not None


def test_collection_membership_retries_only_owned_transactions():
    calls = []

    @collection_write_fence.retry_collection_conflict
    def update(*, session=None):
        calls.append(session)
        if len(calls) < 3:
            raise collection_write_fence.CollectionMembershipChanged()
        return "committed"

    assert update() == "committed"
    assert len(calls) == 3
    calls.clear()
    external_session = object()
    with pytest.raises(collection_write_fence.CollectionMembershipChanged):
        update(session=external_session)
    assert calls == [external_session]


def test_public_catalog_remains_unrestricted_and_correction_disabled():
    from handler.database.catalog_rom_fence import (
        require_catalog_correction_fence_coverage,
    )

    assert catalog_visibility.public_catalog_is_unrestricted()
    assert catalog_visibility.is_public_catalog_rom(12345)
    with pytest.raises(RuntimeError, match="reader coverage incomplete"):
        catalog_visibility.require_catalog_suppression_coverage()
    with pytest.raises(CatalogFenceUnavailable, match="coverage is incomplete"):
        require_catalog_correction_fence_coverage()


def test_collection_handler_membership_and_rollback_on_isolated_database():
    """Exercise actual add/remove SQL; SQLite is not a concurrency proof."""
    from inspect import unwrap

    from sqlalchemy import create_engine, select, text
    from sqlalchemy.orm import Session

    from handler.database.collections_handler import DBCollectionsHandler
    from models.collection import Collection

    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE roms (id INTEGER PRIMARY KEY)"))
        connection.execute(
            text(
                "CREATE TABLE collections (id INTEGER PRIMARY KEY, updated_at TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "CREATE TABLE collections_roms (collection_id INTEGER, rom_id INTEGER, "
                "created_at TIMESTAMP, updated_at TIMESTAMP, "
                "PRIMARY KEY (collection_id, rom_id))"
            )
        )
        connection.execute(text("INSERT INTO roms VALUES (1), (2)"))
        connection.execute(text("INSERT INTO collections (id) VALUES (5)"))
        connection.execute(
            text("INSERT INTO collections_roms (collection_id, rom_id) VALUES (5, 1)")
        )

    handler = object.__new__(DBCollectionsHandler)
    add = unwrap(DBCollectionsHandler.add_roms_to_collection)
    remove = unwrap(DBCollectionsHandler.remove_roms_from_collection)
    query = select(Collection.id)
    with Session(engine) as session:
        add(handler, 5, [1, 2, 999], query=query, session=session)
        session.commit()
        assert set(session.scalars(text("SELECT rom_id FROM collections_roms"))) == {
            1,
            2,
        }
        remove(handler, 5, [1], query=query, session=session)
        assert set(session.scalars(text("SELECT rom_id FROM collections_roms"))) == {2}
        session.rollback()
        assert set(session.scalars(text("SELECT rom_id FROM collections_roms"))) == {
            1,
            2,
        }
    engine.dispose()


@pytest.mark.parametrize("model_name", ["Save", "State"])
def test_private_asset_target_rejects_cross_user_canonical_collision(model_name):
    from handler.database.owned_asset_write_scope import require_private_asset_target
    from models import assets

    session = clean_session()
    session.scalars.return_value.all.return_value = ["emulator"]
    model = getattr(assets, model_name)
    rom = SimpleNamespace(id=1)

    def canonical(rom, filename, emulator):
        return f"/{rom.id}/{emulator}/{filename}"

    with pytest.raises(CatalogFenceUnavailable, match="another user"):
        require_private_asset_target(
            session, model, rom, 2, "file", "/1/emulator/file", canonical
        )
    require_private_asset_target(
        session, model, rom, 2, "file", "/1/other/file", canonical
    )
