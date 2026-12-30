"""Record explicit editorial conflicts and their comparison generation.

Revision ID: 0182_catalog_contrib_conflicts
Revises: 0181_catalog_identity_conflicts
"""

import sqlalchemy as sa
from alembic import op

revision = "0182_catalog_contrib_conflicts"
down_revision = "0181_catalog_identity_conflicts"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("metadata_catalog_curation_events", sa.Column("reason", sa.Text()))
    op.create_table(
        "metadata_catalog_contribution_conflicts",
        sa.Column(
            "field_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_curation_fields.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "base_generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="SET NULL"),
        ),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("detected_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    )
    op.create_index(
        "idx_catalog_contribution_conflict_date",
        "metadata_catalog_contribution_conflicts",
        ["active", "detected_at", "field_id"],
    )


def downgrade():
    op.drop_table("metadata_catalog_contribution_conflicts")
    op.drop_column("metadata_catalog_curation_events", "reason")
