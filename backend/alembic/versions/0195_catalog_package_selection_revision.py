"""Bind package candidate previews to the editorial namespace revision.

Revision ID: 0195_catalog_package_selection_revision
Revises: 0194_catalog_editorial_namespace_revision
"""

import sqlalchemy as sa
from alembic import op

revision = "0195_catalog_package_selection_revision"
down_revision = "0194_catalog_editorial_namespace_revision"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "metadata_catalog_editorial_selections",
        sa.Column("package_global_revision", sa.Integer(), nullable=True),
    )
    op.add_column(
        "metadata_catalog_editorial_selections",
        sa.Column("package_namespace_revision", sa.Integer(), nullable=True),
    )


def downgrade():
    op.drop_column("metadata_catalog_editorial_selections", "package_global_revision")
    op.drop_column(
        "metadata_catalog_editorial_selections", "package_namespace_revision"
    )
