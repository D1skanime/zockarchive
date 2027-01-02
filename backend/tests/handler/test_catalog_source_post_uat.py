"""Catalog source evidence and resume behavior after an interrupted scan."""

from types import SimpleNamespace

import pytest
from sqlalchemy import select
from tools.za_catalog_source_uat_lock import verify_wait

from handler import scan_folder_resume as resume
from handler.database import db_rom_handler
from handler.database.base_handler import sync_session
from handler.database.catalog_source_fence import lock_catalog_sources
from handler.database.scan_write_fence import ScanWriteRejected
from handler.scan_catalog_evidence import (
    lock_scan_source,
    rom_evidence,
    rom_values,
    scan_source_identities,
)
from models.rom import Rom


def _entry(name, rom_id=None):
    return {
        "scan_relative_path": name,
        "logical_fs_path": "synthetic/roms",
        "fs_name": name,
        "inventory_existing_rom_id": rom_id,
    }


def _snapshot():
    return SimpleNamespace(mapping_id=1, revision=2)


class _ResumeSession:
    def __init__(self, rows, roms):
        self.rows = rows
        self.roms = roms

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        pass

    def get_bind(self):
        return SimpleNamespace(dialect=SimpleNamespace(name="sqlite"))

    def scalars(self, _query):
        return self.rows

    def get(self, _model, rom_id):
        return self.roms.get(rom_id)


def _checkpoint(rom, outcome="skipped"):
    return SimpleNamespace(
        relative_path=rom.fs_name,
        outcome=outcome,
        checkpoint={
            "game_result": True,
            "rom_id": rom.id,
            "rom_incarnation": rom.incarnation_token,
            "newly_added": False,
            "metadata_identified": True,
        },
    )


def test_resume_reuses_multiple_roms_in_one_guarded_batch(monkeypatch):
    roms = [
        Rom(id=1, incarnation_token="one", fs_path="synthetic/roms", fs_name="a.gb"),
        Rom(id=2, incarnation_token="two", fs_path="synthetic/roms", fs_name="b.gb"),
    ]
    entries = [_entry(rom.fs_name, rom.id) for rom in roms]
    session = _ResumeSession(
        [_checkpoint(roms[0], "completed"), _checkpoint(roms[1])],
        {r.id: r for r in roms},
    )
    monkeypatch.setattr(resume, "sync_session", lambda: session)
    batches = []

    def prepare(actual_session, batch):
        assert actual_session is session
        batches.append([(g.expected_rom_id, g.initial_evidence[0]) for g in batch])

    monkeypatch.setattr(resume, "prepare_folder_write_scope", prepare)
    remaining, counts = resume.remaining_folder_entries(1, _snapshot(), entries)
    assert remaining == []
    assert counts == {"scanned_roms": 2, "new_roms": 0, "identified_roms": 1}
    assert batches == [[(1, 1), (2, 2)]]


def test_resume_rejects_replaced_rom_before_reusing_checkpoint(monkeypatch):
    rom = Rom(id=1, incarnation_token="new", fs_path="synthetic/roms", fs_name="a.gb")
    row = _checkpoint(rom)
    row.checkpoint["rom_incarnation"] = "old"
    monkeypatch.setattr(resume, "sync_session", lambda: _ResumeSession([row], {1: rom}))
    with pytest.raises(
        resume.SourceEvidenceRejected, match="inventory_conflict_unresolved"
    ):
        resume.remaining_folder_entries(1, _snapshot(), [_entry("a.gb", 1)])


def _guard(rom, name, expected_id):
    return SimpleNamespace(
        fs_path="synthetic/roms",
        fs_name=name,
        physical_identity=None,
        entry={},
        initial_evidence=rom_evidence(rom),
        initial_values=rom_values(rom),
        expected_rom_id=expected_id,
        created_rom_ids=set(),
    )


@pytest.mark.parametrize("change", ["values", "identity", "insert", "unchanged"])
def test_fresh_source_check_after_candidate_was_prepared(platform, change):
    existing = change != "insert"
    rom = None
    if existing:
        rom = db_rom_handler.add_rom(
            Rom(
                platform_id=platform.id,
                fs_path="synthetic/roms",
                fs_name="a.gb",
                name="before",
            )
        )
    with sync_session() as reader:
        reader.connection(execution_options={"isolation_level": "READ COMMITTED"})
        current = reader.get(Rom, rom.id) if rom else None
        guard = _guard(current, "a.gb", rom.id if rom else None)
        prepared = scan_source_identities(reader, guard, platform.id)
        if change == "insert":
            db_rom_handler.add_rom(
                Rom(
                    platform_id=platform.id,
                    fs_path="synthetic/roms",
                    fs_name="a.gb",
                    name="concurrent",
                )
            )
        elif change != "unchanged":
            assert rom is not None
            values = (
                {"name": "changed"} if change == "values" else {"fs_name": "renamed.gb"}
            )
            db_rom_handler.update_rom(rom.id, values)
        if change == "unchanged":
            lock_scan_source(reader, guard, platform.id, prepared)
        else:
            with pytest.raises(
                ScanWriteRejected, match="inventory_conflict_unresolved"
            ):
                lock_scan_source(reader, guard, platform.id, prepared)
        reader.rollback()
    with sync_session() as check:
        rows = list(check.scalars(select(Rom).where(Rom.platform_id == platform.id)))
        assert len(rows) == 1
        assert rows[0].name == (
            "concurrent"
            if change == "insert"
            else "changed" if change == "values" else "before"
        )


def test_reversed_resume_batch_acquires_all_source_keys_before_validation(platform):
    roms = [
        db_rom_handler.add_rom(
            Rom(
                platform_id=platform.id,
                fs_path="synthetic/roms",
                fs_name=name,
                name=name,
            )
        )
        for name in ("a.gb", "b.gb")
    ]
    with sync_session() as session:
        session.connection(execution_options={"isolation_level": "READ COMMITTED"})
        guards = [_guard(session.get(Rom, rom.id), rom.fs_name, rom.id) for rom in roms]
        prepared = [scan_source_identities(session, g, platform.id) for g in guards]
        items = sorted(
            zip(guards, prepared, strict=True),
            key=lambda item: item[1][0][0],
            reverse=True,
        )
        keys = lock_catalog_sources(
            session, (key for _, item in items for key in item[0])
        )
        assert len(keys) == 2 and list(keys) == sorted(keys)
        for guard, evidence in items:
            lock_scan_source(session, guard, platform.id, evidence)
        session.rollback()


def _wait(key, *, held=None, requested_mode="X", held_mode="X"):
    table = "`fixture`.`catalog_source_locks`"
    return (
        1,
        2,
        table,
        "PRIMARY",
        f"'{key}'",
        requested_mode,
        table,
        "PRIMARY",
        f"'{held or key}'",
        held_mode,
    )


@pytest.mark.parametrize(
    "logical,physical", [("a" * 64, "b" * 64), ("b" * 64, "a" * 64)]
)
def test_diagnostic_accepts_first_sorted_logical_or_physical_key(logical, physical):
    first = min(logical, physical)
    assert verify_wait(_wait(first), "collection", logical, physical) == (
        1,
        2,
        "PRIMARY",
        first,
    )


@pytest.mark.parametrize(
    "bad_wait",
    [_wait("b" * 64), _wait("a" * 64, held="b" * 64), _wait("a" * 64, held_mode="S")],
)
def test_diagnostic_rejects_wrong_record_or_mode(bad_wait):
    with pytest.raises(AssertionError):
        verify_wait(bad_wait, "collection", "a" * 64, "b" * 64)
