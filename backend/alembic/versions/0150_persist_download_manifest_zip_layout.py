"""Persist deterministic ZIP64 layout evidence for download manifests.

Revision ID: 0150_persist_download_manifest_zip_layout
Revises: 0149_folder_download_component_kind
"""

import sqlalchemy as sa
from alembic import op

revision = "0150_persist_download_manifest_zip_layout"
down_revision = "0149_folder_download_component_kind"
branch_labels = None
depends_on = None


def _has_unique_constraint(table_name: str, name: str) -> bool:
    return name in {
        constraint["name"]
        for constraint in sa.inspect(op.get_bind()).get_unique_constraints(table_name)
    }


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
            sa.Column("archive_format_revision", sa.String(length=64), nullable=True)
        )
        batch_op.add_column(
            sa.Column("archive_etag", sa.String(length=64), nullable=True)
        )
        batch_op.add_column(
            sa.Column("archive_member_count", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("archive_total_size_bytes", sa.BigInteger(), nullable=True)
        )
        batch_op.create_check_constraint(
            "ck_download_manifests_archive_member_count",
            "archive_member_count IS NULL OR archive_member_count > 0",
        )
        batch_op.create_check_constraint(
            "ck_download_manifests_archive_total_size",
            "archive_total_size_bytes IS NULL OR archive_total_size_bytes >= 0",
        )

    with op.batch_alter_table("download_manifest_components") as batch_op:
        if not _has_unique_constraint(
            "download_manifest_components",
            "uq_download_manifest_components_id_manifest",
        ):
            batch_op.create_unique_constraint(
                "uq_download_manifest_components_id_manifest", ["id", "manifest_id"]
            )
    with op.batch_alter_table("download_manifest_members") as batch_op:
        if not _has_unique_constraint(
            "download_manifest_members",
            "uq_download_manifest_members_id_component",
        ):
            batch_op.create_unique_constraint(
                "uq_download_manifest_members_id_component",
                ["id", "download_manifest_component_id"],
            )

    op.create_table(
        "download_manifest_archive_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("manifest_id", sa.String(length=36), nullable=False),
        sa.Column("download_manifest_component_id", sa.Integer(), nullable=False),
        sa.Column("download_manifest_member_id", sa.Integer(), nullable=False),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("crc32", sa.BigInteger(), nullable=False),
        sa.Column("local_header_offset", sa.BigInteger(), nullable=False),
        sa.Column("data_offset", sa.BigInteger(), nullable=False),
        sa.Column("data_length", sa.BigInteger(), nullable=False),
        sa.Column("central_directory_offset", sa.BigInteger(), nullable=False),
        sa.Column("central_directory_length", sa.BigInteger(), nullable=False),
        *_timestamps(),
        sa.ForeignKeyConstraint(
            ["manifest_id"], ["download_manifests.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["download_manifest_component_id", "manifest_id"],
            [
                "download_manifest_components.id",
                "download_manifest_components.manifest_id",
            ],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["download_manifest_member_id", "download_manifest_component_id"],
            [
                "download_manifest_members.id",
                "download_manifest_members.download_manifest_component_id",
            ],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "manifest_id",
            "ordinal",
            name="uq_download_manifest_archive_entries_manifest_ordinal",
        ),
        sa.UniqueConstraint(
            "manifest_id",
            "download_manifest_member_id",
            name="uq_download_manifest_archive_entries_manifest_member",
        ),
        sa.CheckConstraint(
            "ordinal >= 0", name="ck_download_manifest_archive_entries_ordinal"
        ),
        sa.CheckConstraint(
            "crc32 >= 0 AND crc32 <= 4294967295",
            name="ck_download_manifest_archive_entries_crc32",
        ),
        sa.CheckConstraint(
            "data_length >= 0", name="ck_download_manifest_archive_entries_length"
        ),
    )
    op.create_index(
        "ix_download_manifest_archive_entries_manifest_ordinal",
        "download_manifest_archive_entries",
        ["manifest_id", "ordinal"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_download_manifest_archive_entries_manifest_ordinal",
        table_name="download_manifest_archive_entries",
    )
    op.drop_table("download_manifest_archive_entries")
    with op.batch_alter_table("download_manifest_members") as batch_op:
        batch_op.drop_constraint(
            "uq_download_manifest_members_id_component", type_="unique"
        )
    with op.batch_alter_table("download_manifest_components") as batch_op:
        batch_op.drop_constraint(
            "uq_download_manifest_components_id_manifest", type_="unique"
        )
    with op.batch_alter_table("download_manifests") as batch_op:
        batch_op.drop_constraint(
            "ck_download_manifests_archive_total_size", type_="check"
        )
        batch_op.drop_constraint(
            "ck_download_manifests_archive_member_count", type_="check"
        )
        batch_op.drop_column("archive_total_size_bytes")
        batch_op.drop_column("archive_member_count")
        batch_op.drop_column("archive_etag")
        batch_op.drop_column("archive_format_revision")
