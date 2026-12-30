"""Add resumable provider labels for catalog contributions.

Revision ID: 0180_catalog_provider_index
Revises: 0179_catalog_title_search
"""

import sqlalchemy as sa
from alembic import op

revision = "0180_catalog_provider_index"
down_revision = "0179_catalog_title_search"
branch_labels = None
depends_on = None


def _timestamps():
    return [
        sa.Column(
            name,
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    ]


def upgrade():
    op.create_table(
        "metadata_catalog_contribution_provider_builds",
        sa.Column("namespace", sa.String(120), primary_key=True),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("cursor", sa.Integer(), nullable=False),
        sa.Column("processed", sa.Integer(), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "metadata_catalog_contribution_providers",
        sa.Column(
            "field_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_curation_fields.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("provider", sa.String(120), primary_key=True),
        *_timestamps(),
    )
    op.create_index(
        "idx_catalog_contribution_provider",
        "metadata_catalog_contribution_providers",
        ["provider", "field_id"],
    )


def downgrade():
    op.drop_table("metadata_catalog_contribution_providers")
    op.drop_table("metadata_catalog_contribution_provider_builds")
