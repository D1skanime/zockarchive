"""Create persistent transaction lock rows for catalog source identities."""

import sqlalchemy as sa
from alembic import op  # type: ignore[attr-defined]

revision = "0205_catalog_source_locks"
down_revision = "0204_folder_review_requests"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "catalog_source_locks",
        sa.Column("identity_digest", sa.String(64), primary_key=True),
    )


def downgrade():
    op.drop_table("catalog_source_locks")
