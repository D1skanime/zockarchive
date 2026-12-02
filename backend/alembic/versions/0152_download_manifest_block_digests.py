"""Persist manifest-owned fixed-block SHA-256 evidence.

Revision ID: 0152_download_manifest_block_digests
Revises: 0151_bind_download_manifest_archive_snapshot
"""

import sqlalchemy as sa
from alembic import op

revision = "0152_download_manifest_block_digests"
down_revision = "0151_bind_download_manifest_archive_snapshot"
branch_labels = None
depends_on = None


def _timestamps():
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
    with op.batch_alter_table("download_manifests") as batch_op:
        batch_op.add_column(
            sa.Column("block_hash_algorithm", sa.String(length=32), nullable=True)
        )
        batch_op.add_column(
            sa.Column("block_hash_revision", sa.String(length=64), nullable=True)
        )
        batch_op.add_column(
            sa.Column("block_size_bytes", sa.BigInteger(), nullable=True)
        )

    op.create_table(
        "download_manifest_block_digests",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("download_manifest_member_id", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("byte_length", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["download_manifest_member_id"],
            ["download_manifest_members.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "download_manifest_member_id",
            "ordinal",
            name="uq_download_manifest_block_digests_member_ordinal",
        ),
        sa.CheckConstraint(
            "ordinal >= 0", name="ck_download_manifest_block_digests_ordinal"
        ),
        sa.CheckConstraint(
            "byte_length > 0", name="ck_download_manifest_block_digests_length"
        ),
        sa.CheckConstraint(
            "length(sha256) = 64 AND sha256 = lower(sha256)",
            name="ck_download_manifest_block_digests_sha256",
        ),
    )
    op.create_index(
        "ix_download_manifest_block_digests_member_ordinal",
        "download_manifest_block_digests",
        ["download_manifest_member_id", "ordinal"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_download_manifest_block_digests_member_ordinal",
        table_name="download_manifest_block_digests",
    )
    op.drop_table("download_manifest_block_digests")
    with op.batch_alter_table("download_manifests") as batch_op:
        batch_op.drop_column("block_size_bytes")
        batch_op.drop_column("block_hash_revision")
        batch_op.drop_column("block_hash_algorithm")
