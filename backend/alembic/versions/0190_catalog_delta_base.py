"""Persist a verified delta's base for activation and historical visibility.

Revision ID: 0190_catalog_delta_base
Revises: 0189_catalog_conflict_risk
"""

import sqlalchemy as sa
from alembic import op

revision = "0190_catalog_delta_base"
down_revision = "0189_catalog_conflict_risk"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "metadata_catalog_generations",
        sa.Column("base_manifest_digest", sa.String(64), nullable=True),
    )


def downgrade():
    op.drop_column("metadata_catalog_generations", "base_manifest_digest")
