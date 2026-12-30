"""Track editorial writes for consistent revision-bound package generation.

Revision ID: 0194_catalog_editorial_namespace_revision
Revises: 0193_catalog_identifier_review
"""

import sqlalchemy as sa
from alembic import op

revision = "0194_catalog_editorial_namespace_revision"
down_revision = "0193_catalog_identifier_review"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "metadata_catalog_editorial_namespace_revisions",
        sa.Column("namespace", sa.String(120), primary_key=True),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="0"),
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


def downgrade():
    op.drop_table("metadata_catalog_editorial_namespace_revisions")
