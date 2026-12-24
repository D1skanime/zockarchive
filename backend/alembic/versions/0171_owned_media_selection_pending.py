"""Allow automatic owned-media selections to wait for later publication.

Revision ID: 0171_owned_media_selection_pending
Revises: 0170_owned_media_initialization_state
"""

import sqlalchemy as sa
from alembic import op

revision = "0171_owned_media_selection_pending"
down_revision = "0170_owned_media_initialization_state"
branch_labels = None
depends_on = None

_TABLE = "rom_owned_media_selection_states"
_PENDING = "automatic_pending"


def upgrade() -> None:
    """Widen the non-native enum storage for the pending automatic state."""
    op.alter_column(
        _TABLE,
        "origin",
        existing_type=sa.String(length=len("automatic")),
        type_=sa.String(length=len(_PENDING)),
        existing_nullable=False,
    )


def downgrade() -> None:
    """Collapse pending intent to the older automatic state before narrowing."""
    op.execute(
        sa.text(
            "UPDATE rom_owned_media_selection_states "
            "SET origin = :automatic WHERE origin = :pending"
        ).bindparams(automatic="automatic", pending=_PENDING)
    )
    op.alter_column(
        _TABLE,
        "origin",
        existing_type=sa.String(length=len(_PENDING)),
        type_=sa.String(length=len("automatic")),
        existing_nullable=False,
    )
