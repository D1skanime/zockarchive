"""Persist durable download order execution and attempt lineage.

Revision ID: 0165_download_order_attempts
Revises: 0164_download_original_part_plan
"""

import sqlalchemy as sa
from alembic import op

revision = "0165_download_order_attempts"
down_revision = "0164_download_original_part_plan"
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
    op.create_table(
        "download_orders",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("rom_id", sa.Integer(), nullable=False),
        sa.Column("manifest_id", sa.String(36), nullable=False),
        sa.Column("manifest_order_id", sa.String(36), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        *_timestamps(),
        sa.CheckConstraint(
            "mode IN ('standard', 'enhanced')", name="ck_download_orders_mode"
        ),
        sa.CheckConstraint(
            "status IN ('active', 'completed', 'cancelled', 'failed', 'stale')",
            name="ck_download_orders_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rom_id"], ["roms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["manifest_id"], ["download_manifests.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["manifest_order_id"], ["download_manifest_orders.id"], ondelete="RESTRICT"
        ),
    )
    op.create_index(
        "ix_download_orders_user_status", "download_orders", ["user_id", "status"]
    )
    op.create_index(
        "ix_download_orders_manifest_mode", "download_orders", ["manifest_id", "mode"]
    )
    op.create_table(
        "download_order_entries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("order_id", sa.String(36), nullable=False),
        sa.Column("plan_entry_id", sa.Integer(), nullable=False),
        sa.Column("public_id", sa.String(36), nullable=False, unique=True),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("expected_bytes", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("durable_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column(
            "verified_bytes", sa.BigInteger(), nullable=False, server_default="0"
        ),
        sa.Column("claim_token", sa.String(36), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "durable_bytes >= 0", name="ck_download_order_entries_durable"
        ),
        sa.CheckConstraint(
            "verified_bytes >= 0", name="ck_download_order_entries_verified"
        ),
        sa.CheckConstraint(
            "status IN ('queued', 'active', 'completed', 'verified', 'cancelled', 'failed')",
            name="ck_download_order_entries_status",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"], ["download_orders.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["plan_entry_id"],
            ["download_manifest_plan_entries.id"],
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "order_id", "plan_entry_id", name="uq_download_order_entry_plan"
        ),
    )
    op.create_index(
        "ix_download_order_entries_order_status",
        "download_order_entries",
        ["order_id", "status"],
    )
    op.create_table(
        "download_order_attempts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("entry_id", sa.String(36), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column(
            "observed_bytes", sa.BigInteger(), nullable=False, server_default="0"
        ),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("ended_at", sa.TIMESTAMP(timezone=True), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "observed_bytes >= 0", name="ck_download_order_attempts_observed"
        ),
        sa.CheckConstraint(
            "status IN ('active', 'completed', 'cancelled', 'failed')",
            name="ck_download_order_attempts_status",
        ),
        sa.ForeignKeyConstraint(
            ["entry_id"], ["download_order_entries.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint(
            "entry_id", "sequence", name="uq_download_order_attempt_sequence"
        ),
    )
    op.create_index(
        "ix_download_order_attempts_entry_status",
        "download_order_attempts",
        ["entry_id", "status"],
    )
    op.create_table(
        "download_order_observations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("attempt_id", sa.String(36), nullable=False),
        sa.Column("byte_offset", sa.BigInteger(), nullable=False),
        sa.Column("byte_length", sa.BigInteger(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint(
            "byte_offset >= 0", name="ck_download_order_observations_offset"
        ),
        sa.CheckConstraint(
            "byte_length >= 0", name="ck_download_order_observations_length"
        ),
        sa.ForeignKeyConstraint(
            ["attempt_id"], ["download_order_attempts.id"], ondelete="CASCADE"
        ),
    )
    op.create_table(
        "download_order_part_facts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("attempt_id", sa.String(36), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("byte_length", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "byte_length >= 0", name="ck_download_order_part_facts_length"
        ),
        sa.CheckConstraint(
            "kind IN ('durable', 'verified')", name="ck_download_order_part_facts_kind"
        ),
        sa.ForeignKeyConstraint(
            ["attempt_id"], ["download_order_attempts.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint(
            "attempt_id", "kind", name="uq_download_order_part_fact_kind"
        ),
    )


def downgrade() -> None:
    op.drop_table("download_order_part_facts")
    op.drop_table("download_order_observations")
    op.drop_index(
        "ix_download_order_attempts_entry_status", table_name="download_order_attempts"
    )
    op.drop_table("download_order_attempts")
    op.drop_index(
        "ix_download_order_entries_order_status", table_name="download_order_entries"
    )
    op.drop_table("download_order_entries")
    op.drop_index("ix_download_orders_manifest_mode", table_name="download_orders")
    op.drop_index("ix_download_orders_user_status", table_name="download_orders")
    op.drop_table("download_orders")
