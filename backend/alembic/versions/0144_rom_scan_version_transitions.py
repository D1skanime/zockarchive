"""Record scan-originated ROM version replacements.

Revision ID: 0144_rom_scan_version_transitions
Revises: 0149_folder_download_component_kind
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.mysql import TIMESTAMP as MYSQL_TIMESTAMP

revision = "0144_rom_scan_version_transitions"
down_revision = "0149_folder_download_component_kind"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rom_version_transitions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "rom_id",
            sa.Integer(),
            sa.ForeignKey("roms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("incarnation_token", sa.String(length=32), nullable=False),
        sa.Column(
            "from_updated_at",
            sa.TIMESTAMP(timezone=True).with_variant(
                MYSQL_TIMESTAMP(fsp=6), "mysql", "mariadb"
            ),
            nullable=False,
        ),
        sa.Column(
            "to_updated_at",
            sa.TIMESTAMP(timezone=True).with_variant(
                MYSQL_TIMESTAMP(fsp=6), "mysql", "mariadb"
            ),
            nullable=False,
        ),
        sa.Column("origin", sa.String(length=16), nullable=False),
        sa.Column(
            "scan_operation_id",
            sa.String(length=36),
            sa.ForeignKey("scan_operations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_rom_version_transition_lookup",
        "rom_version_transitions",
        ["rom_id", "incarnation_token", "from_updated_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rom_version_transition_lookup", table_name="rom_version_transitions"
    )
    op.drop_table("rom_version_transitions")
