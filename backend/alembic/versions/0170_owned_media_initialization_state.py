"""Persist independent first-selection intent for owned ROM media.

Revision ID: 0170_owned_media_initialization_state
Revises: 0169_metadata_catalog_foundation

No historical selection is inferred. The absence of a row deliberately keeps
legacy roles unknown until a future explicit identification transition.
"""

import sqlalchemy as sa
from alembic import op

revision = "0170_owned_media_initialization_state"
down_revision = "0169_metadata_catalog_foundation"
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
        "rom_owned_media_selection_states",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("rom_id", sa.Integer(), nullable=False),
        sa.Column(
            "selection_role",
            sa.Enum(
                "hero",
                "logo",
                "screenshots",
                "backgrounds",
                name="romownedmediaselectionrole",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "origin",
            sa.Enum(
                "automatic",
                "manual",
                name="romownedmediaselectionorigin",
                native_enum=False,
            ),
            nullable=False,
        ),
        *_timestamps(),
        sa.ForeignKeyConstraint(["rom_id"], ["roms.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "rom_id",
            "selection_role",
            name="uq_rom_owned_media_selection_state_role",
        ),
    )


def downgrade() -> None:
    op.drop_table("rom_owned_media_selection_states")
