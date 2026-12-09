"""Add optional focal coordinates to owned Hero media.

Revision ID: 0160_add_owned_media_focus
Revises: 0157_add_owned_media_hero

The coordinates are optional metadata.  The application keeps them as a
complete pair, while this additive migration intentionally leaves historical
and non-Hero media unset.
"""

import sqlalchemy as sa
from alembic import op

revision = "0160_add_owned_media_focus"
down_revision = "0157_add_owned_media_hero"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "rom_owned_media", sa.Column("focus_x", sa.Numeric(5, 2), nullable=True)
    )
    op.add_column(
        "rom_owned_media", sa.Column("focus_y", sa.Numeric(5, 2), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("rom_owned_media", "focus_y")
    op.drop_column("rom_owned_media", "focus_x")
