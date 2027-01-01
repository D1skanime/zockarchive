"""Isolated regression checks for public catalog reader boundaries."""

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from handler.database import catalog_visibility
from handler.database.collections_handler import DBCollectionsHandler
from handler.database.roms_handler import DBRomsHandler
from models.collection import VirtualCollection
from models.rom import Rom


@pytest.fixture
def catalog_session():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        for statement in (
            "CREATE TABLE platforms (id INTEGER, slug TEXT, name TEXT)",
            "CREATE TABLE roms (id INTEGER, platform_id INTEGER, name TEXT, path_cover_l TEXT, name_sort_key TEXT)",
            "CREATE TABLE rom_files (id INTEGER, file_name TEXT, created_at TEXT)",
            "CREATE TABLE track_meta (rom_file_id INTEGER, rom_id INTEGER, title TEXT, artist TEXT, album TEXT, genre TEXT, year INTEGER, track INTEGER, disc INTEGER, duration_seconds REAL, has_embedded_cover BOOLEAN, cover_path TEXT)",
            "CREATE TABLE virtual_collection_roms (type TEXT, name TEXT, rom_id INTEGER)",
            "INSERT INTO platforms VALUES (1, 'fixture', 'Fixture')",
            "INSERT INTO roms VALUES (11, 1, 'Alpha', '', 'Alpha'), (12, 1, 'Beta', '', 'Beta')",
            "INSERT INTO rom_files VALUES (21, 'a.ogg', NULL), (22, 'b.ogg', NULL)",
            "INSERT INTO track_meta VALUES (21, 11, 'First', 'Artist A', 'Album A', 'Genre A', 2001, 1, 1, 10, 0, NULL), (22, 12, 'Second', 'Artist B', 'Album B', 'Genre B', 2002, 1, 1, 20, 0, NULL)",
            "INSERT INTO virtual_collection_roms VALUES ('genre', 'Fixture', 11), ('genre', 'Fixture', 12)",
        ):
            connection.execute(text(statement))
    with Session(engine) as session:
        yield session
    engine.dispose()


def test_music_tracks_and_facets_follow_public_policy(catalog_session, monkeypatch):
    handler = DBRomsHandler()
    tracks = handler.get_music_tracks.__wrapped__
    facet = handler.get_music_facet.__wrapped__

    def read():
        rows, total = tracks(handler, session=catalog_session)
        facets = {
            field: facet(handler, field=field, session=catalog_session)
            for field in ("artists", "albums", "genres", "years")
        }
        return {row.rom_id for row in rows}, total, facets

    ids, total, facets = read()
    assert ids == {11, 12} and total == 2
    assert all(count == 2 for _, count in facets.values())
    monkeypatch.setattr(
        catalog_visibility, "public_catalog_predicate", lambda: Rom.id != 12
    )
    ids, total, facets = read()
    assert ids == {11} and total == 1
    assert {
        field: [row.value for row in rows] for field, (rows, _) in facets.items()
    } == {
        "artists": ["Artist A"],
        "albums": ["Album A"],
        "genres": ["Genre A"],
        "years": [2001],
    }
    assert all(count == 1 for _, count in facets.values())


def test_virtual_membership_replaces_previously_loaded_ids(
    catalog_session, monkeypatch
):
    handler = DBCollectionsHandler()
    collection = VirtualCollection(type="genre", name="Fixture", rom_ids={11, 12})
    visibility = handler._virtual_visibility([], [])
    handler._restrict_virtual_members(catalog_session, [collection], visibility)
    assert collection.rom_ids == {11, 12}

    monkeypatch.setattr(
        catalog_visibility, "public_catalog_predicate", lambda: Rom.id != 12
    )
    visibility = handler._virtual_visibility([], [])
    handler._restrict_virtual_members(catalog_session, [collection], visibility)
    assert collection.rom_ids == {11}
    visibility = handler._virtual_visibility([], [11])
    handler._restrict_virtual_members(catalog_session, [collection], visibility)
    assert collection.rom_ids == set()


def test_restricted_id_index_bypasses_warm_cache(catalog_session, monkeypatch):
    from handler.database import roms_query_results

    class Cache:
        def get(self, key):
            return b"[11, 12]"

    monkeypatch.setattr(roms_query_results, "sync_cache", Cache())
    monkeypatch.setattr(roms_query_results, "_filter_values_cache_version", lambda: "0")
    handler = DBRomsHandler()
    read = handler.get_rom_id_index.__wrapped__
    query = select(Rom).order_by(Rom.id)
    assert read(handler, query, cache_key="fixture", session=catalog_session) == [
        11,
        12,
    ]
    monkeypatch.setattr(
        catalog_visibility, "public_catalog_predicate", lambda: Rom.id != 12
    )
    restricted = query.where(catalog_visibility.public_catalog_predicate())
    assert read(handler, restricted, cache_key="fixture", session=catalog_session) == [
        11
    ]
