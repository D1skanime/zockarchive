"""Record individual proposed-identifier decisions and checked generation.

Revision ID: 0193_catalog_identifier_review
Revises: 0192_catalog_public_context
"""

import sqlalchemy as sa
from alembic import op

revision = "0193_catalog_identifier_review"
down_revision = "0192_catalog_public_context"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "metadata_catalog_identifier_contribution_decisions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "field_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_curation_fields.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")
        ),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("provider_group_id", sa.String(64)),
        sa.Column("provider_group_revision", sa.Integer()),
        sa.Column("identity_group_id", sa.String(64)),
        sa.Column("identity_group_revision", sa.Integer()),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "uq_catalog_identifier_contribution_revision",
        "metadata_catalog_identifier_contribution_decisions",
        ["field_id", "revision"],
        unique=True,
    )


def downgrade():
    op.drop_table("metadata_catalog_identifier_contribution_decisions")
