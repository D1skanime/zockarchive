"""Persist exact scan exclusions with catalog lifecycle removal.

Revision ID: 0143_exact_catalog_exclusions
Revises: 0149_folder_download_component_kind
"""

import sqlalchemy as sa
from alembic import op

revision = "0143_exact_catalog_exclusions"
down_revision = "0149_folder_download_component_kind"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "catalog_scan_exclusions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("platform_id", sa.Integer(), nullable=False),
        sa.Column("logical_path", sa.String(length=700), nullable=False),
        sa.Column("nested", sa.Boolean(), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["platform_id"],
            ["platforms.id"],
            name="fk_catalog_scan_exclusions_platform_id",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "platform_id",
            "logical_path",
            "nested",
            name="uq_catalog_scan_exclusions_identity",
        ),
    )
    op.create_index(
        "ix_catalog_scan_exclusions_platform",
        "catalog_scan_exclusions",
        ["platform_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_catalog_scan_exclusions_platform", "catalog_scan_exclusions")
    op.drop_table("catalog_scan_exclusions")
