"""Add the durable Hero role without reinterpreting historical artwork.

Revision ID: 0157_add_owned_media_hero
Revises: 0156_libretro_title_screen_metadata

Historical provider inventories do not retain a provider-native Hero evidence
marker.  The migration therefore deliberately moves no artwork rows: guessing
would risk changing an active background.  The small ledger remains the
exclusive downgrade evidence if a future compatible migration ever records a
proven reclassification.
"""

import sqlalchemy as sa
from alembic import op

revision = "0157_add_owned_media_hero"
down_revision = "0156_libretro_title_screen_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("romownedmediarole", "rom_owned_media", type_="check")
    op.create_check_constraint(
        "romownedmediarole",
        "rom_owned_media",
        "role IN ('cover', 'screenshot', 'artwork', 'logo', 'hero', 'soundtrack')",
    )
    op.add_column(
        "roms", sa.Column("active_owned_hero_media_id", sa.Integer(), nullable=True)
    )
    op.create_foreign_key(
        "fk_roms_active_owned_hero_media",
        "roms",
        "rom_owned_media",
        ["active_owned_hero_media_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_table(
        "rom_owned_media_hero_migration_ledger",
        sa.Column("media_id", sa.Integer(), primary_key=True),
    )


def downgrade() -> None:
    connection = op.get_bind()
    later_heroes = connection.execute(
        sa.text(
            "SELECT 1 FROM rom_owned_media WHERE role = 'hero' "
            "AND id NOT IN (SELECT media_id FROM rom_owned_media_hero_migration_ledger)"
        )
    ).first()
    if later_heroes is not None:
        raise RuntimeError(
            "Cannot downgrade Hero media while non-migration Hero rows exist; "
            "remove or migrate those rows explicitly first."
        )
    op.execute(
        "UPDATE rom_owned_media SET role = 'artwork' "
        "WHERE id IN (SELECT media_id FROM rom_owned_media_hero_migration_ledger)"
    )
    op.execute("UPDATE roms SET active_owned_hero_media_id = NULL")
    op.drop_table("rom_owned_media_hero_migration_ledger")
    op.drop_constraint("fk_roms_active_owned_hero_media", "roms", type_="foreignkey")
    op.drop_column("roms", "active_owned_hero_media_id")
    op.drop_constraint("romownedmediarole", "rom_owned_media", type_="check")
    op.create_check_constraint(
        "romownedmediarole",
        "rom_owned_media",
        "role IN ('cover', 'screenshot', 'artwork', 'logo', 'soundtrack')",
    )
