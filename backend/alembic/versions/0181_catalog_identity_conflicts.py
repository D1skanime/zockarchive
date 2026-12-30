"""Persist candidate identity conflicts and individual review decisions.

Revision ID: 0181_catalog_identity_conflicts
Revises: 0180_catalog_provider_index
"""

import sqlalchemy as sa
from alembic import op

revision = "0181_catalog_identity_conflicts"
down_revision = "0180_catalog_provider_index"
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
    op.create_table(
        "metadata_catalog_identity_conflict_builds",
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("entry_cursor", sa.Integer(), nullable=False),
        sa.Column("identifier_cursor", sa.Integer(), nullable=False),
        sa.Column("processed", sa.Integer(), nullable=False),
        *_timestamps()
    )
    op.create_table(
        "metadata_catalog_identity_conflict_groups",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("group_key", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("platform_key", sa.String(120), nullable=True),
        sa.Column("provider_value", sa.String(255), nullable=True),
        sa.Column("catalog_id", sa.String(64), nullable=True),
        sa.Column("member_count", sa.Integer(), nullable=False),
        sa.Column("is_conflict", sa.Boolean(), nullable=False),
        sa.Column("detected_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("review_status", sa.String(24), nullable=False),
        *_timestamps()
    )
    op.create_index(
        "uq_catalog_identity_conflict_group",
        "metadata_catalog_identity_conflict_groups",
        ["generation_id", "group_key"],
        unique=True,
    )
    op.create_index(
        "idx_catalog_identity_conflict_page",
        "metadata_catalog_identity_conflict_groups",
        ["generation_id", "is_conflict", "id"],
    )
    op.create_index(
        "idx_catalog_identity_conflict_date",
        "metadata_catalog_identity_conflict_groups",
        ["generation_id", "is_conflict", "detected_at", "id"],
    )
    op.create_table(
        "metadata_catalog_identity_conflict_members",
        sa.Column(
            "group_id",
            sa.String(64),
            sa.ForeignKey(
                "metadata_catalog_identity_conflict_groups.id", ondelete="CASCADE"
            ),
            primary_key=True,
        ),
        sa.Column("member_key", sa.String(64), primary_key=True),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("provider_value", sa.String(255), nullable=False),
        *_timestamps()
    )
    op.create_table(
        "metadata_catalog_identity_conflict_decisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "group_id",
            sa.String(64),
            sa.ForeignKey(
                "metadata_catalog_identity_conflict_groups.id", ondelete="CASCADE"
            ),
            nullable=False,
        ),
        sa.Column(
            "actor_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        *_timestamps()
    )
    op.create_index(
        "uq_catalog_identity_decision_revision",
        "metadata_catalog_identity_conflict_decisions",
        ["group_id", "revision"],
        unique=True,
    )


def downgrade():
    op.drop_table("metadata_catalog_identity_conflict_decisions")
    op.drop_table("metadata_catalog_identity_conflict_members")
    op.drop_table("metadata_catalog_identity_conflict_groups")
    op.drop_table("metadata_catalog_identity_conflict_builds")
