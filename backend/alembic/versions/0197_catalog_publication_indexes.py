"""Index ordered publication membership and semantic retraction checks.

Revision ID: 0197_catalog_publication_indexes
Revises: 0196_catalog_publications
"""

from alembic import op

revision = "0197_catalog_publication_indexes"
down_revision = "0196_catalog_publications"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_curation_draft_field_id",
        "metadata_catalog_curation_fields",
        ["draft_id", "id"],
    )
    op.create_index(
        "idx_catalog_evidence_independence_state",
        "metadata_catalog_evidence_index",
        ["independence_key", "evidence_state", "generation_id", "id"],
    )


def downgrade():
    op.drop_index(
        "idx_catalog_evidence_independence_state",
        table_name="metadata_catalog_evidence_index",
    )
    op.drop_index(
        "idx_catalog_curation_draft_field_id",
        table_name="metadata_catalog_curation_fields",
    )
