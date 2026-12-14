"""Persist immutable original-file and raw-part download plans.

Revision ID: 0164_download_original_part_plan
Revises: 0163_source_version_evidence
"""

import sqlalchemy as sa
from alembic import op

revision = "0164_download_original_part_plan"
down_revision = "0163_source_version_evidence"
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
        "download_manifest_orders",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("manifest_id", sa.String(length=36), nullable=False),
        sa.Column("revision", sa.String(length=64), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["manifest_id"], ["download_manifests.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("manifest_id"),
    )
    op.create_table(
        "download_manifest_plan_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("public_id", sa.String(length=36), nullable=False),
        sa.Column("order_id", sa.String(length=36), nullable=False),
        sa.Column("manifest_member_id", sa.Integer(), nullable=False),
        sa.Column("source_version_id", sa.String(length=36), nullable=False),
        sa.Column("source_block_digest_id", sa.Integer(), nullable=True),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("destination", sa.String(length=700), nullable=False),
        sa.Column("byte_offset", sa.BigInteger(), nullable=False),
        sa.Column("byte_length", sa.BigInteger(), nullable=False),
        sa.Column("evidence_sha256", sa.String(length=64), nullable=True),
        sa.Column("evidence_block_start", sa.Integer(), nullable=True),
        sa.Column("evidence_block_end", sa.Integer(), nullable=True),
        *_timestamps(),
        sa.CheckConstraint(
            "ordinal >= 0", name="ck_download_manifest_plan_entries_ordinal"
        ),
        sa.CheckConstraint(
            "byte_offset >= 0", name="ck_download_manifest_plan_entries_offset"
        ),
        sa.CheckConstraint(
            "byte_length >= 0", name="ck_download_manifest_plan_entries_length"
        ),
        sa.CheckConstraint(
            "evidence_block_start IS NULL OR evidence_block_start >= 0",
            name="ck_download_manifest_plan_entries_evidence_start",
        ),
        sa.CheckConstraint(
            "evidence_block_end IS NULL OR evidence_block_end >= evidence_block_start",
            name="ck_download_manifest_plan_entries_evidence_end",
        ),
        sa.CheckConstraint(
            "kind IN ('archive_member', 'original_companion', 'transfer_part', 'digest_block')",
            name="ck_download_manifest_plan_entries_kind",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"], ["download_manifest_orders.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["manifest_member_id"],
            ["download_manifest_members.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_version_id"], ["download_source_versions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["source_block_digest_id"],
            ["download_source_version_block_digests.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "order_id",
            "ordinal",
            name="uq_download_manifest_plan_entries_order_ordinal",
        ),
        sa.UniqueConstraint(
            "public_id", name="uq_download_manifest_plan_entries_public_id"
        ),
    )
    op.create_index(
        "ix_download_manifest_plan_entries_order_kind",
        "download_manifest_plan_entries",
        ["order_id", "kind"],
    )
    op.create_index(
        "ix_download_manifest_plan_entries_source_version",
        "download_manifest_plan_entries",
        ["source_version_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_download_manifest_plan_entries_source_version",
        table_name="download_manifest_plan_entries",
    )
    op.drop_index(
        "ix_download_manifest_plan_entries_order_kind",
        table_name="download_manifest_plan_entries",
    )
    op.drop_table("download_manifest_plan_entries")
    op.drop_table("download_manifest_orders")
