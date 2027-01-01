"""Exercise manifest ownership and order association on isolated SQLite rows."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from handler.database import download_manifest_access as access
from models.base import BaseModel
from models.download_manifest import DownloadManifestPlanEntryKind
from models.rom import Rom


def test_order_entry_is_bound_to_its_visible_owned_manifest(monkeypatch):
    engine = create_engine("sqlite://")
    # Only lookup semantics are under test; production constraints and migrations
    # have separate coverage. Empty auxiliary tables satisfy eager relationships.
    with engine.begin() as conn:
        for table in BaseModel.metadata.tables.values():
            columns = []
            for col in table.columns:
                sql_type = "INTEGER" if col.type.python_type in (int, bool) else "TEXT"
                columns.append(f'"{col.name}" {sql_type}')
            conn.exec_driver_sql(f'CREATE TABLE "{table.name}" ({", ".join(columns)})')
        expires = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        conn.exec_driver_sql("INSERT INTO roms (id) VALUES (11), (12)")
        conn.exec_driver_sql(
            "INSERT INTO download_manifests (id,user_id,rom_id,status,expires_at) VALUES "
            "('visible',7,11,'revoked',?),('hidden',7,12,'revoked',?)",
            (expires, expires),
        )
        conn.exec_driver_sql(
            "INSERT INTO download_manifest_orders (id,manifest_id,revision) VALUES "
            "('order-visible','visible','r'),('order-hidden','hidden','r')"
        )
        conn.exec_driver_sql(
            "INSERT INTO download_manifest_plan_entries "
            "(id,public_id,order_id,ordinal,kind,destination,byte_offset,byte_length) VALUES "
            "(1,'public-visible','order-visible',0,'archive_member','a',0,1),"
            "(2,'public-hidden','order-hidden',0,'archive_member','b',0,1),"
            "(3,'digest','order-visible',1,'digest_block','c',0,1)"
        )
    monkeypatch.setattr(access, "public_catalog_predicate", lambda: Rom.id != 12)
    with Session(engine) as session:
        entry = access.transfer_manifest_plan_entry(
            session, "visible", 7, "public-visible"
        )
        assert (
            entry is not None
            and entry.kind == DownloadManifestPlanEntryKind.ARCHIVE_MEMBER
        )
        assert (
            access.transfer_manifest_plan_entry(session, "visible", 8, "public-visible")
            is None
        )
        assert (
            access.transfer_manifest_plan_entry(session, "visible", 7, "public-hidden")
            is None
        )
        assert (
            access.transfer_manifest_plan_entry(session, "hidden", 7, "public-hidden")
            is None
        )
        assert (
            access.transfer_manifest_plan_entry(session, "visible", 7, "digest") is None
        )
