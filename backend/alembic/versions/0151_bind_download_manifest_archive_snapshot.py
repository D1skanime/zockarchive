"""Bind resumable manifest ZIPs to a storage-issued immutable generation.

Revision ID: 0151_bind_download_manifest_archive_snapshot
Revises: 0150_persist_download_manifest_zip_layout
"""

import sqlalchemy as sa
from alembic import op

revision = "0151_bind_download_manifest_archive_snapshot"
down_revision = "0150_persist_download_manifest_zip_layout"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("download_manifests") as batch_op:
        batch_op.add_column(
            sa.Column("archive_generation_binding", sa.String(length=64), nullable=True)
        )
    with op.batch_alter_table("download_manifest_members") as batch_op:
        batch_op.add_column(
            sa.Column("immutable_generation", sa.String(length=512), nullable=True)
        )


def downgrade() -> None:
    with op.batch_alter_table("download_manifest_members") as batch_op:
        batch_op.drop_column("immutable_generation")
    with op.batch_alter_table("download_manifests") as batch_op:
        batch_op.drop_column("archive_generation_binding")
