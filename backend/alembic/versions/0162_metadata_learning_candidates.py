"""Materialize bounded active metadata-learning candidates.

Revision ID: 0162_metadata_learning_candidates
Revises: 0161_metadata_learning
"""

import sqlalchemy as sa
from alembic import op

revision = "0162_metadata_learning_candidates"
down_revision = "0161_metadata_learning"
branch_labels = None
depends_on = None


def _timestamps() -> list[sa.Column]:
    return [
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
    ]


def upgrade() -> None:
    op.add_column(
        "metadata_learning_model_states",
        sa.Column(
            "derived_state_version",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.create_table(
        "metadata_learning_candidates",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("platform_id", sa.Integer(), nullable=False),
        sa.Column("source_context", sa.String(length=700), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("provider_id", sa.String(length=255), nullable=False),
        sa.Column("selected_title", sa.String(length=700), nullable=False),
        sa.Column("selected_features", sa.JSON(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["event_id"], ["metadata_learning_events.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["platform_id"], ["platforms.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "idx_metadata_learning_candidate_event",
        "metadata_learning_candidates",
        ["event_id"],
        unique=True,
    )
    op.create_index(
        "idx_metadata_learning_candidate_target",
        "metadata_learning_candidates",
        ["platform_id", "provider", "provider_id"],
    )
    op.create_table(
        "metadata_learning_candidate_tokens",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("candidate_id", sa.Integer(), nullable=False),
        sa.Column("platform_id", sa.Integer(), nullable=False),
        sa.Column("token", sa.String(length=80), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["candidate_id"], ["metadata_learning_candidates.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["platform_id"], ["platforms.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "uq_metadata_learning_candidate_token",
        "metadata_learning_candidate_tokens",
        ["candidate_id", "token"],
        unique=True,
    )
    op.create_index(
        "idx_metadata_learning_candidate_token_lookup",
        "metadata_learning_candidate_tokens",
        ["platform_id", "token", "candidate_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_metadata_learning_candidate_token_lookup",
        table_name="metadata_learning_candidate_tokens",
    )
    op.drop_index(
        "uq_metadata_learning_candidate_token",
        table_name="metadata_learning_candidate_tokens",
    )
    op.drop_table("metadata_learning_candidate_tokens")
    op.drop_index(
        "idx_metadata_learning_candidate_target",
        table_name="metadata_learning_candidates",
    )
    op.drop_index(
        "idx_metadata_learning_candidate_event",
        table_name="metadata_learning_candidates",
    )
    op.drop_table("metadata_learning_candidates")
    op.drop_column("metadata_learning_model_states", "derived_state_version")
