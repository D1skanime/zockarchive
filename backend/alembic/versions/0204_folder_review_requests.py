"""Persist idempotency keys for private folder review commands."""

import sqlalchemy as sa
from alembic import op

revision = "0204_folder_review_requests"
down_revision = "0203_rom_source_identity"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scan_folder_review_requests",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("request_key", sa.String(96), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("run_id", sa.String(64), nullable=False),
        sa.Column("progress", sa.Text()),
        sa.Column("decision_id", sa.Integer()),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.UniqueConstraint("actor_id", "request_key", name="uq_folder_review_request"),
    )
    op.create_index(
        "ix_scan_folder_review_requests_run_id",
        "scan_folder_review_requests",
        ["run_id"],
    )


def downgrade():
    op.drop_index(
        "ix_scan_folder_review_requests_run_id",
        table_name="scan_folder_review_requests",
    )
    op.drop_table("scan_folder_review_requests")
