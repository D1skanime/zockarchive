"""Persist Libretro title-screen media metadata.

Revision ID: 0156_libretro_title_screen_metadata
Revises: 0155_active_owned_logo_candidates
"""

import sqlalchemy as sa
from alembic import op

from utils.database import CustomJSON

revision = "0156_libretro_title_screen_metadata"
down_revision = "0155_active_owned_logo_candidates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "roms",
        sa.Column("libretro_metadata", CustomJSON(), nullable=True),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_column("roms", "libretro_metadata")
