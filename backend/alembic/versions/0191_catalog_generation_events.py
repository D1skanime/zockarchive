"""Record future generation activation and rollback events.

Revision ID: 0191_catalog_generation_events
Revises: 0190_catalog_delta_base
"""

import sqlalchemy as sa
from alembic import op

revision = "0191_catalog_generation_events"
down_revision = "0190_catalog_delta_base"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "metadata_catalog_generation_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "previous_generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")
        ),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "idx_catalog_generation_event_page",
        "metadata_catalog_generation_events",
        ["generation_id", "id"],
    )


def downgrade():
    # Dropping the table also removes its index and foreign keys on both engines.
    op.drop_table("metadata_catalog_generation_events")
