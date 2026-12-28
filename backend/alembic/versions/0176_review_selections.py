"""Add durable selection snapshots and reservation audit rows.

Revision ID: 0176_review_selections
Revises: 0175_review_case_priority
"""

import sqlalchemy as sa
from alembic import op

revision = "0176_review_selections"
down_revision = "0175_review_case_priority"
branch_labels = None
depends_on = None


def timestamps():
    return [
        sa.Column(
            name,
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        )
        for name in ("created_at", "updated_at")
    ]


def upgrade():
    op.add_column(
        "intelligence_review_cases", sa.Column("reserved_by_selection", sa.String(36))
    )
    op.create_table(
        "intelligence_review_selections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "actor_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("filters", sa.JSON(), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False, server_default="filtered"),
        sa.Column("permission_digest", sa.String(64), nullable=False),
        sa.Column("generation_revision", sa.Integer(), nullable=False),
        sa.Column("authority_version", sa.Integer(), nullable=False),
        sa.Column("outbox_watermark", sa.Integer(), nullable=False),
        sa.Column("cursor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("previewed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("selected_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("processed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("conflict_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_code", sa.String(64)),
        *timestamps(),
    )
    op.create_index(
        "ix_review_selection_owner",
        "intelligence_review_selections",
        ["actor_id", "id"],
    )
    op.create_table(
        "intelligence_review_selection_items",
        sa.Column(
            "selection_id",
            sa.String(36),
            sa.ForeignKey("intelligence_review_selections.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "case_id",
            sa.Integer(),
            sa.ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("expected_revision", sa.Integer(), nullable=False),
        sa.Column("resulting_revision", sa.Integer()),
        sa.Column("excluded", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("state", sa.String(24), nullable=False),
        *timestamps(),
    )
    op.create_index(
        "ix_review_selection_item_pending",
        "intelligence_review_selection_items",
        ["selection_id", "state", "case_id"],
    )


def downgrade():
    op.drop_table("intelligence_review_selection_items")
    op.drop_table("intelligence_review_selections")
    op.drop_column("intelligence_review_cases", "reserved_by_selection")
