"""Persist revocable metadata-learning evidence and derived local state.

Revision ID: 0161_metadata_learning
Revises: 0160_add_owned_media_focus
"""

import sqlalchemy as sa
from alembic import op

revision = "0161_metadata_learning"
down_revision = "0160_add_owned_media_focus"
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
    event_kind = sa.Enum(
        "confirm", "retract", name="metadatalearningeventkind", native_enum=False
    )
    op.create_table(
        "metadata_learning_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("kind", event_kind, nullable=False),
        sa.Column("platform_id", sa.Integer(), nullable=False),
        sa.Column("rom_id", sa.Integer(), nullable=True),
        sa.Column("source_name", sa.String(length=700), nullable=False),
        sa.Column("source_context", sa.String(length=700), nullable=False),
        sa.Column("target_provider", sa.String(length=64), nullable=True),
        sa.Column("target_id", sa.String(length=255), nullable=True),
        sa.Column("replaced_provider", sa.String(length=64), nullable=True),
        sa.Column("replaced_id", sa.String(length=255), nullable=True),
        sa.Column("candidates", sa.JSON(), nullable=False),
        sa.Column("features", sa.JSON(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("retracted_event_id", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        *_timestamps(),
        sa.ForeignKeyConstraint(["platform_id"], ["platforms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rom_id"], ["roms.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"]),
        sa.ForeignKeyConstraint(
            ["retracted_event_id"], ["metadata_learning_events.id"], ondelete="SET NULL"
        ),
        sa.UniqueConstraint("idempotency_key", name="uq_metadata_learning_event_key"),
    )
    op.create_index(
        "idx_metadata_learning_event_platform",
        "metadata_learning_events",
        ["platform_id", "is_active"],
    )
    op.create_table(
        "metadata_learning_links",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("platform_id", sa.Integer(), nullable=False),
        sa.Column("source_context", sa.String(length=700), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("provider_id", sa.String(length=255), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("explanation", sa.Text(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(["platform_id"], ["platforms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["event_id"], ["metadata_learning_events.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint(
            "platform_id", "source_context", name="uq_metadata_learning_link_context"
        ),
    )
    op.create_table(
        "metadata_learning_model_states",
        sa.Column("scope_key", sa.String(length=64), primary_key=True),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("coefficients", sa.JSON(), nullable=False),
        sa.Column("active_event_count", sa.Integer(), nullable=False),
        sa.Column("trained_at", sa.TIMESTAMP(timezone=True), nullable=True),
        *_timestamps(),
    )


def downgrade() -> None:
    op.drop_table("metadata_learning_model_states")
    op.drop_table("metadata_learning_links")
    op.drop_index(
        "idx_metadata_learning_event_platform", table_name="metadata_learning_events"
    )
    op.drop_table("metadata_learning_events")
