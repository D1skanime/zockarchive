"""Bind directory choices to their initial listing and validated subtree.

Revision ID: 0202_folder_decision_scope
Revises: 0201_folder_inventory_runs
"""

import sqlalchemy as sa
from alembic import op

revision = "0202_folder_decision_scope"
down_revision = "0201_folder_inventory_runs"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("scan_folder_decisions", sa.Column("listing_digest", sa.String(64)))
    op.add_column("scan_folder_decisions", sa.Column("listing_count", sa.BigInteger()))
    op.add_column(
        "scan_folder_decisions",
        sa.Column(
            "pending_tree", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )


def downgrade():
    op.drop_column("scan_folder_decisions", "pending_tree")
    op.drop_column("scan_folder_decisions", "listing_count")
    op.drop_column("scan_folder_decisions", "listing_digest")
