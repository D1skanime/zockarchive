"""Store community editorial selection snapshots.

Revision ID: 0183_catalog_edit_selection
Revises: 0182_catalog_contrib_conflicts
"""

import sqlalchemy as sa
from alembic import op

revision = "0183_catalog_edit_selection"
down_revision = "0182_catalog_contrib_conflicts"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "metadata_catalog_editorial_selections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "actor_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("credential_id", sa.Integer()),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("projection_version", sa.Integer(), nullable=False),
        sa.Column("target", sa.String(24), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("filters", sa.JSON(), nullable=False),
        sa.Column("permission_digest", sa.String(64), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("cursor", sa.Text()),
        sa.Column("selected_count", sa.Integer(), nullable=False),
        sa.Column("excluded_count", sa.Integer(), nullable=False),
        sa.Column("processed_count", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(64)),
        sa.Column("failed_stage", sa.String(24)),
        sa.Column("preview_revision", sa.Integer()),
        sa.Column("preview_attempt", sa.Integer(), nullable=False),
        sa.Column("preview_action", sa.String(32)),
        sa.Column("preview_counts", sa.JSON()),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    )
    op.create_index(
        "idx_catalog_selection_owner",
        "metadata_catalog_editorial_selections",
        ["actor_id", "id"],
    )
    op.create_table(
        "metadata_catalog_editorial_selection_items",
        sa.Column(
            "selection_id",
            sa.String(36),
            sa.ForeignKey(
                "metadata_catalog_editorial_selections.id", ondelete="CASCADE"
            ),
            primary_key=True,
        ),
        sa.Column("source_id", sa.Integer(), primary_key=True),
        sa.Column("expected_revision", sa.Integer(), nullable=False),
        sa.Column("excluded", sa.Boolean(), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("resulting_revision", sa.Integer()),
        sa.Column("outcome", sa.String(64)),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    )
    op.create_index(
        "idx_catalog_selection_pending",
        "metadata_catalog_editorial_selection_items",
        ["selection_id", "state", "source_id"],
    )
    op.create_table(
        "metadata_catalog_editorial_conflict_items",
        sa.Column(
            "selection_id",
            sa.String(36),
            sa.ForeignKey(
                "metadata_catalog_editorial_selections.id", ondelete="CASCADE"
            ),
            primary_key=True,
        ),
        sa.Column("source_key", sa.String(80), primary_key=True),
        sa.Column("expected_revision", sa.Integer(), nullable=False),
        sa.Column("excluded", sa.Boolean(), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("outcome", sa.String(64)),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    )
    op.create_index(
        "idx_catalog_conflict_selection_pending",
        "metadata_catalog_editorial_conflict_items",
        ["selection_id", "state", "source_key"],
    )


def downgrade():
    op.drop_table("metadata_catalog_editorial_conflict_items")
    op.drop_table("metadata_catalog_editorial_selection_items")
    op.drop_table("metadata_catalog_editorial_selections")
