"""Retain individually dismissed download-order history entries.

Revision ID: 0167_dismiss_download_order_entries
Revises: 0166_dismiss_download_order_history
"""

import sqlalchemy as sa
from alembic import op

revision = "0167_dismiss_download_order_entries"
down_revision = "0166_dismiss_download_order_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "download_order_entries",
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("download_order_entries", "dismissed_at")
