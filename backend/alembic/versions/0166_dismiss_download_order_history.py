"""Retain dismissed download-order history outside the overview.

Revision ID: 0166_dismiss_download_order_history
Revises: 0165_download_order_attempts
"""

import sqlalchemy as sa
from alembic import op

revision = "0166_dismiss_download_order_history"
down_revision = "0165_download_order_attempts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "download_orders",
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("download_orders", "dismissed_at")
