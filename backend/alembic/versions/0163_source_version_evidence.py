"""Store reusable immutable source-version integrity evidence.

Revision ID: 0163_source_version_evidence
Revises: 0162_metadata_learning_candidates
"""

import sqlalchemy as sa
from alembic import op

revision = "0163_source_version_evidence"
down_revision = "0162_metadata_learning_candidates"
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
        "download_source_versions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("manifest_member_id", sa.Integer(), nullable=False),
        sa.Column("source_binding", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=True),
        sa.Column("crc32", sa.BigInteger(), nullable=True),
        sa.Column("mtime_ns", sa.BigInteger(), nullable=True),
        sa.Column("device", sa.BigInteger(), nullable=True),
        sa.Column("inode", sa.BigInteger(), nullable=True),
        sa.Column("immutable_generation", sa.String(length=512), nullable=True),
        sa.Column("block_hash_algorithm", sa.String(length=32), nullable=True),
        sa.Column("block_hash_revision", sa.String(length=64), nullable=True),
        sa.Column("block_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column(
            "prepared_bytes",
            sa.BigInteger(),
            nullable=False,
            server_default=sa.text("0"),
        ),
        sa.Column("failure_reason", sa.String(length=255), nullable=True),
        sa.Column("claim_token", sa.String(length=36), nullable=True),
        *_timestamps(),
        sa.CheckConstraint("size_bytes >= 0", name="ck_download_source_versions_size"),
        sa.CheckConstraint(
            "prepared_bytes >= 0", name="ck_download_source_versions_prepared"
        ),
        sa.CheckConstraint(
            "crc32 IS NULL OR (crc32 >= 0 AND crc32 <= 4294967295)",
            name="ck_download_source_versions_crc32",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'preparing', 'ready', 'failed')",
            name="ck_download_source_versions_status",
        ),
        sa.ForeignKeyConstraint(
            ["manifest_member_id"],
            ["rom_component_manifest_members.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "manifest_member_id",
            "source_binding",
            name="uq_download_source_versions_member_binding",
        ),
    )
    op.create_index(
        "ix_download_source_versions_status_claim",
        "download_source_versions",
        ["status", "claim_token"],
    )
    op.create_table(
        "download_source_version_block_digests",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_version_id", sa.String(length=36), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("byte_length", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        *_timestamps(),
        sa.CheckConstraint(
            "ordinal >= 0", name="ck_download_source_version_blocks_ordinal"
        ),
        sa.CheckConstraint(
            "byte_length > 0", name="ck_download_source_version_blocks_length"
        ),
        sa.CheckConstraint(
            "length(sha256) = 64 AND sha256 = lower(sha256)",
            name="ck_download_source_version_blocks_sha256",
        ),
        sa.ForeignKeyConstraint(
            ["source_version_id"], ["download_source_versions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_version_id",
            "ordinal",
            name="uq_download_source_version_blocks_ordinal",
        ),
    )
    op.create_index(
        "ix_download_source_version_blocks_ordinal",
        "download_source_version_block_digests",
        ["source_version_id", "ordinal"],
    )
    with op.batch_alter_table("download_manifest_members") as batch_op:
        batch_op.add_column(
            sa.Column("source_version_id", sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_download_manifest_members_source_version",
            "download_source_versions",
            ["source_version_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_index(
            "ix_download_manifest_members_source_version", ["source_version_id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("download_manifest_members") as batch_op:
        batch_op.drop_index("ix_download_manifest_members_source_version")
        batch_op.drop_constraint(
            "fk_download_manifest_members_source_version", type_="foreignkey"
        )
        batch_op.drop_column("source_version_id")
    op.drop_index(
        "ix_download_source_version_blocks_ordinal",
        table_name="download_source_version_block_digests",
    )
    op.drop_table("download_source_version_block_digests")
    op.drop_index(
        "ix_download_source_versions_status_claim",
        table_name="download_source_versions",
    )
    op.drop_table("download_source_versions")
