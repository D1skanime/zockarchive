"""Add optional active owned-logo references without a parallel media store.

Revision ID: 0155_active_owned_logo_candidates
Revises: 0154_rom_source_directory_identity
"""

import sqlalchemy as sa
from alembic import op

revision = "0155_active_owned_logo_candidates"
down_revision = "0154_rom_source_directory_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("romownedmediarole", "rom_owned_media", type_="check")
    op.create_check_constraint(
        "romownedmediarole",
        "rom_owned_media",
        "role IN ('cover', 'screenshot', 'artwork', 'logo', 'soundtrack')",
    )
    op.add_column(
        "roms",
        sa.Column("active_owned_logo_media_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_roms_active_owned_logo_media",
        "roms",
        "rom_owned_media",
        ["active_owned_logo_media_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    # Remove references and rows that the pre-logo role constraint cannot retain.
    # This happens while the nullable pointer is still available.
    op.execute(
        "UPDATE roms SET active_owned_logo_media_id = NULL "
        "WHERE active_owned_logo_media_id IN "
        "(SELECT id FROM rom_owned_media WHERE role = 'logo')"
    )
    op.execute("DELETE FROM rom_owned_media WHERE role = 'logo'")
    op.drop_constraint("fk_roms_active_owned_logo_media", "roms", type_="foreignkey")
    op.drop_column("roms", "active_owned_logo_media_id")
    op.drop_constraint("romownedmediarole", "rom_owned_media", type_="check")
    op.create_check_constraint(
        "romownedmediarole",
        "rom_owned_media",
        "role IN ('cover', 'screenshot', 'artwork', 'soundtrack')",
    )
