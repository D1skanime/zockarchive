"""Index factual conflict-risk filters without inferring downstream harm.

Revision ID: 0189_catalog_conflict_risk
Revises: 0188_catalog_conflict_deps
"""

from alembic import op

revision = "0189_catalog_conflict_risk"
down_revision = "0188_catalog_conflict_deps"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_identity_conflict_risk",
        "metadata_catalog_identity_conflict_groups",
        ["generation_id", "is_conflict", "review_status", "detected_at", "id"],
    )
    op.create_index(
        "idx_catalog_contribution_conflict_risk",
        "metadata_catalog_contribution_conflicts",
        ["active", "base_generation_id", "detected_at", "field_id"],
    )


def downgrade():
    op.drop_index(
        "idx_catalog_contribution_conflict_risk",
        table_name="metadata_catalog_contribution_conflicts",
    )
    op.drop_index(
        "idx_catalog_identity_conflict_risk",
        table_name="metadata_catalog_identity_conflict_groups",
    )
