"""Index bounded community evidence candidate pages.

Revision ID: 0199_catalog_evidence_pages
Revises: 0198_catalog_selection_cleanup
"""

from alembic import op

revision = "0199_catalog_evidence_pages"
down_revision = "0198_catalog_selection_cleanup"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_evidence_page_platform",
        "metadata_catalog_community_evidence",
        ["generation_id", "platform_key", "state", "id"],
    )
    op.create_index(
        "idx_catalog_evidence_page_provider",
        "metadata_catalog_community_evidence",
        ["generation_id", "platform_key", "provider_namespace", "state", "id"],
    )


def downgrade():
    op.drop_index(
        "idx_catalog_evidence_page_provider",
        table_name="metadata_catalog_community_evidence",
    )
    op.drop_index(
        "idx_catalog_evidence_page_platform",
        table_name="metadata_catalog_community_evidence",
    )
