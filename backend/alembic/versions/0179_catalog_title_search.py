"""Add a resumable, generation-scoped catalog title search projection.

Revision ID: 0179_catalog_title_search
Revises: 0178_catalog_editorial_revisions
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.mysql import VARBINARY

revision = "0179_catalog_title_search"
down_revision = "0178_catalog_editorial_revisions"
branch_labels = None
depends_on = None


def _timestamps():
    return [
        sa.Column(
            name,
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        )
        for name in ("created_at", "updated_at")
    ]


def upgrade():
    op.create_index(
        "idx_catalog_identifier_value_entry",
        "metadata_catalog_identifiers",
        ["value", "entry_id"],
    )
    op.create_table(
        "metadata_catalog_title_builds",
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("cursor", sa.Integer(), nullable=False),
        sa.Column("pending_entry_id", sa.Integer(), nullable=True),
        sa.Column("gram_offset", sa.Integer(), nullable=False),
        sa.Column("processed", sa.Integer(), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "metadata_catalog_search_titles",
        sa.Column(
            "entry_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("normalized_title", sa.Text(), nullable=False),
        *_timestamps(),
    )
    op.create_table(
        "metadata_catalog_title_grams",
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "gram",
            sa.LargeBinary(12).with_variant(VARBINARY(12), "mysql", "mariadb"),
            primary_key=True,
        ),
        sa.Column(
            "entry_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        *_timestamps(),
    )
    op.create_index(
        "idx_catalog_title_gram_entry", "metadata_catalog_title_grams", ["entry_id"]
    )


def downgrade():
    op.drop_table("metadata_catalog_title_grams")
    op.drop_table("metadata_catalog_search_titles")
    op.drop_table("metadata_catalog_title_builds")
    op.drop_index(
        "idx_catalog_identifier_value_entry", table_name="metadata_catalog_identifiers"
    )
