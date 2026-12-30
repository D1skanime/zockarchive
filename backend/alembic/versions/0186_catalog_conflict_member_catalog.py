"""Support bounded identity membership scans for conflict analysis.

Revision ID: 0186_catalog_conflict_member
Revises: 0185_catalog_link_identity
"""

from alembic import op

revision = "0186_catalog_conflict_member"
down_revision = "0185_catalog_link_identity"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_conflict_member_catalog",
        "metadata_catalog_identity_conflict_members",
        ["group_id", "catalog_id"],
    )


def downgrade():
    op.drop_index(
        "idx_catalog_conflict_member_catalog",
        table_name="metadata_catalog_identity_conflict_members",
    )
