"""Index bounded cleanup of abandoned community selections.

Revision ID: 0198_catalog_selection_cleanup
Revises: 0197_catalog_publication_indexes
"""

from alembic import op

revision = "0198_catalog_selection_cleanup"
down_revision = "0197_catalog_publication_indexes"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_selection_cleanup",
        "metadata_catalog_editorial_selections",
        ["state", "updated_at", "id"],
    )


def downgrade():
    op.drop_index(
        "idx_catalog_selection_cleanup",
        table_name="metadata_catalog_editorial_selections",
    )
