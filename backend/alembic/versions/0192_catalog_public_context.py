"""Require an explicit public-context decision for portable learning evidence.

Revision ID: 0192_catalog_public_context
Revises: 0191_catalog_generation_events
"""

import sqlalchemy as sa
from alembic import op

revision = "0192_catalog_public_context"
down_revision = "0191_catalog_generation_events"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "metadata_catalog_curation_fields",
        sa.Column(
            "public_context_confirmed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "metadata_catalog_curation_events",
        sa.Column("previous_public_context_confirmed", sa.Boolean(), nullable=True),
    )


def downgrade():
    op.drop_column(
        "metadata_catalog_curation_events", "previous_public_context_confirmed"
    )
    op.drop_column("metadata_catalog_curation_fields", "public_context_confirmed")
