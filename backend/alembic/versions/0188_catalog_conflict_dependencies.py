"""Index stored evidence and scan references for bounded conflict analysis.

Revision ID: 0188_catalog_conflict_deps
Revises: 0187_catalog_evidence_editorial
"""

from alembic import op

revision = "0188_catalog_conflict_deps"
down_revision = "0187_catalog_evidence_editorial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_evidence_identity_page",
        "metadata_catalog_community_evidence",
        ["identity_link_id", "id"],
    )
    op.create_index("ix_review_case_rom", "intelligence_review_cases", ["rom_id", "id"])


def downgrade():
    op.drop_index("ix_review_case_rom", table_name="intelligence_review_cases")
    op.drop_index(
        "idx_catalog_evidence_identity_page",
        table_name="metadata_catalog_community_evidence",
    )
