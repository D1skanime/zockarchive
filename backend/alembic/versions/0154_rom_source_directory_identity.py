"""Store descriptor-derived directory identity without historical backfill.

Revision ID: 0154_rom_source_directory_identity
Revises: 0153_merge_download_and_catalog_heads
"""

import sqlalchemy as sa
from alembic import op

revision = "0154_rom_source_directory_identity"
down_revision = "0153_merge_download_and_catalog_heads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rom_source_directory_identities",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("rom_id", sa.Integer(), nullable=False),
        sa.Column("storage_root_id", sa.Integer(), nullable=False),
        sa.Column("device", sa.BigInteger(), nullable=False),
        sa.Column("inode", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["rom_id"],
            ["roms.id"],
            name="fk_rom_source_directory_identities_rom_id",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("rom_id", name="uq_rom_source_directory_identities_rom_id"),
        sa.UniqueConstraint(
            "storage_root_id",
            "device",
            "inode",
            name="uq_rom_source_directory_identities_root_device_inode",
        ),
    )


def downgrade() -> None:
    op.drop_table("rom_source_directory_identities")
