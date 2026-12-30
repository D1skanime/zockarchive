"""Make complete ROM source identities unique within a platform.

Revision ID: 0203_rom_source_identity
Revises: 0202_folder_decision_scope
"""

import hashlib
import json

import sqlalchemy as sa
from alembic import op

revision = "0203_rom_source_identity"
down_revision = "0202_folder_decision_scope"
branch_labels = None
depends_on = None


def _source_key(path, name):
    if not isinstance(path, str) or not isinstance(name, str):
        raise ValueError("invalid_rom_source_identity")
    data = json.dumps([path, name], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def upgrade():
    op.add_column("roms", sa.Column("fs_source_key", sa.String(64), nullable=True))
    connection = op.get_bind()
    roms = sa.table(
        "roms",
        sa.column("id", sa.Integer),
        sa.column("fs_path", sa.String),
        sa.column("fs_name", sa.String),
        sa.column("fs_source_key", sa.String),
    )
    last_id = 0
    while True:
        rows = connection.execute(
            sa.select(roms.c.id, roms.c.fs_path, roms.c.fs_name)
            .where(roms.c.id > last_id)
            .order_by(roms.c.id)
            .limit(500)
        ).all()
        if not rows:
            break
        for row in rows:
            connection.execute(
                sa.text(
                    "UPDATE roms SET fs_source_key = :source_key WHERE id = :rom_id"
                ),
                {"source_key": _source_key(row.fs_path, row.fs_name), "rom_id": row.id},
            )
        last_id = rows[-1].id
    with op.batch_alter_table("roms") as batch:
        batch.alter_column("fs_source_key", existing_type=sa.String(64), nullable=False)
        batch.drop_index("idx_roms_platform_id_fs_name")
        batch.create_index("idx_roms_platform_id_fs_name", ["platform_id", "fs_name"])
        batch.create_index(
            "uq_roms_platform_source_key", ["platform_id", "fs_source_key"], unique=True
        )


def downgrade():
    connection = op.get_bind()
    duplicate = connection.execute(
        sa.text(
            "SELECT 1 FROM roms GROUP BY platform_id, fs_name HAVING COUNT(*) > 1 LIMIT 1"
        )
    ).first()
    if duplicate:
        raise ValueError("rom_source_identity_downgrade_conflict")
    with op.batch_alter_table("roms") as batch:
        batch.drop_index("uq_roms_platform_source_key")
        batch.drop_index("idx_roms_platform_id_fs_name")
        batch.create_index(
            "idx_roms_platform_id_fs_name", ["platform_id", "fs_name"], unique=True
        )
        batch.drop_column("fs_source_key")
