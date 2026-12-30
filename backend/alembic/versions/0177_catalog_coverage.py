"""Persist resumable catalog description coverage projections.

Revision ID: 0177_catalog_coverage
Revises: 0176_review_selections
"""

import sqlalchemy as sa
from alembic import op

revision = "0177_catalog_coverage"
down_revision = "0176_review_selections"
branch_labels = None
depends_on = None


def _timestamps():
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
    op.create_index(
        "idx_catalog_identifier_provider_entry",
        "metadata_catalog_identifiers",
        ["namespace", "entry_id"],
    )
    op.create_index(
        "idx_catalog_identifier_page",
        "metadata_catalog_identifiers",
        ["entry_id", "id"],
    )
    op.create_index(
        "idx_catalog_text_page", "metadata_catalog_localized_texts", ["entry_id", "id"]
    )
    op.create_index(
        "idx_catalog_entry_page",
        "metadata_catalog_entries",
        ["generation_id", "state", "id"],
    )
    op.create_table(
        "metadata_catalog_coverage_builds",
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("cursor", sa.Integer(), nullable=False),
        sa.Column("processed", sa.Integer(), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "metadata_catalog_coverage_platforms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("platform_key", sa.String(120), nullable=False),
        sa.Column("platform_missing", sa.Boolean(), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("descriptions", sa.JSON(), nullable=False),
        *_timestamps(),
    )
    op.create_index(
        "uq_catalog_coverage_platform",
        "metadata_catalog_coverage_platforms",
        ["generation_id", "platform_missing", "platform_key"],
        unique=True,
    )


def downgrade():
    op.drop_index(
        "idx_catalog_identifier_provider_entry",
        table_name="metadata_catalog_identifiers",
    )
    op.drop_table("metadata_catalog_coverage_platforms")
    op.drop_table("metadata_catalog_coverage_builds")
    op.drop_index("idx_catalog_entry_page", table_name="metadata_catalog_entries")
    op.drop_index(
        "idx_catalog_text_page", table_name="metadata_catalog_localized_texts"
    )
    op.drop_index(
        "idx_catalog_identifier_page", table_name="metadata_catalog_identifiers"
    )
