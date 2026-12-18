"""Persist scan-derived download classification facts.

Revision ID: 0168_download_preparation_classification
Revises: 0167_dismiss_download_order_entries
"""

import sqlalchemy as sa
from alembic import op

revision = "0168_download_preparation_classification"
down_revision = "0167_dismiss_download_order_entries"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "rom_components",
        sa.Column(
            "download_readiness",
            sa.String(length=20),
            nullable=False,
            server_default="unknown",
        ),
    )
    op.add_column(
        "rom_component_manifest_members",
        sa.Column(
            "detected_download_category",
            sa.String(length=20),
            nullable=False,
            server_default="unassigned",
        ),
    )
    op.add_column(
        "rom_component_manifest_members",
        sa.Column("manual_download_category", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "rom_component_manifest_members",
        sa.Column(
            "download_classification",
            sa.String(length=20),
            nullable=False,
            server_default="unassigned",
        ),
    )
    with op.batch_alter_table("rom_components") as batch_op:
        batch_op.alter_column("download_readiness", server_default=None)
    with op.batch_alter_table("rom_component_manifest_members") as batch_op:
        batch_op.alter_column("detected_download_category", server_default=None)
        batch_op.alter_column("download_classification", server_default=None)


def downgrade() -> None:
    op.drop_column("rom_component_manifest_members", "download_classification")
    op.drop_column("rom_component_manifest_members", "manual_download_category")
    op.drop_column("rom_component_manifest_members", "detected_download_category")
    op.drop_column("rom_components", "download_readiness")
