"""Index bounded local-link existence checks for conflict impact review.

Revision ID: 0185_catalog_link_identity
Revises: 0184_catalog_editorial_jobs
"""

from alembic import op

revision = "0185_catalog_link_identity"
down_revision = "0184_catalog_editorial_jobs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_local_link_identity",
        "metadata_catalog_local_links",
        ["namespace", "catalog_id", "state"],
    )


def downgrade():
    op.drop_index(
        "idx_catalog_local_link_identity", table_name="metadata_catalog_local_links"
    )
