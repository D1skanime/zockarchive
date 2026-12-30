"""Add revision and event history to private catalog contributions.

Revision ID: 0178_catalog_editorial_revisions
Revises: 0177_catalog_coverage
"""

import sqlalchemy as sa
from alembic import op

revision = "0178_catalog_editorial_revisions"
down_revision = "0177_catalog_coverage"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "idx_catalog_evidence_conflict_date",
        "metadata_catalog_community_evidence",
        ["generation_id", "state", "created_at", "id"],
    )
    op.add_column(
        "metadata_catalog_curation_fields",
        sa.Column("revision", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "metadata_catalog_curation_fields",
        sa.Column(
            "review_status", sa.String(24), nullable=False, server_default="draft"
        ),
    )
    op.create_table(
        "metadata_catalog_curation_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "field_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_curation_fields.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("field_name", sa.String(64), nullable=False),
        sa.Column("locale", sa.String(35), nullable=False),
        sa.Column(
            "actor_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(24), nullable=False),
        sa.Column("previous_value", sa.Text(), nullable=True),
        sa.Column("previous_provenance", sa.JSON(), nullable=True),
        sa.Column("previous_rights_confirmed", sa.Boolean(), nullable=True),
        sa.Column("previous_review_status", sa.String(24), nullable=True),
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
        "uq_catalog_curation_event_revision",
        "metadata_catalog_curation_events",
        ["field_id", "revision"],
        unique=True,
    )
    op.create_index(
        "idx_catalog_curation_event_history",
        "metadata_catalog_curation_events",
        ["namespace", "catalog_id", "id"],
    )
    op.create_index(
        "idx_catalog_curation_review",
        "metadata_catalog_curation_fields",
        ["review_status", "field", "locale", "id"],
    )
    op.create_index(
        "idx_catalog_curation_date",
        "metadata_catalog_curation_fields",
        ["created_at", "id"],
    )


def downgrade():
    op.drop_index(
        "idx_catalog_curation_date", table_name="metadata_catalog_curation_fields"
    )
    op.drop_index(
        "idx_catalog_evidence_conflict_date",
        table_name="metadata_catalog_community_evidence",
    )
    op.drop_index(
        "idx_catalog_curation_review", table_name="metadata_catalog_curation_fields"
    )
    op.drop_table("metadata_catalog_curation_events")
    op.drop_column("metadata_catalog_curation_fields", "review_status")
    op.drop_column("metadata_catalog_curation_fields", "revision")
