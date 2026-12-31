"""Store local mapping-bound folder decisions and operator events.

Revision ID: 0200_scan_folder_decisions
Revises: 0199_catalog_evidence_pages
"""

import sqlalchemy as sa
from alembic import op

revision = "0200_scan_folder_decisions"
down_revision = "0199_catalog_evidence_pages"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scan_folder_decisions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("mapping_id", sa.Integer(), nullable=False),
        sa.Column("storage_root_id", sa.Integer(), nullable=False),
        sa.Column("mapping_relative_path", sa.String(700), nullable=False),
        sa.Column("binding_digest", sa.String(64), nullable=False),
        sa.Column("relative_path", sa.String(700), nullable=False),
        sa.Column("path_digest", sa.String(64), nullable=False),
        sa.Column("classifier_version", sa.Integer(), nullable=False),
        sa.Column("structure_digest", sa.String(64), nullable=False),
        sa.Column("entry_count", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("provenance", sa.String(32), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "mapping_id",
            "binding_digest",
            "path_digest",
            name="uq_scan_folder_binding_path",
        ),
    )
    op.create_table(
        "scan_folder_decision_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("decision_id", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("provenance", sa.String(32), nullable=False),
        sa.Column("classifier_version", sa.Integer(), nullable=False),
        sa.Column("structure_digest", sa.String(64), nullable=False),
        sa.Column("entry_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_scan_folder_decision_events_decision_id",
        "scan_folder_decision_events",
        ["decision_id"],
    )


def downgrade():
    op.drop_index(
        "ix_scan_folder_decision_events_decision_id",
        table_name="scan_folder_decision_events",
    )
    op.drop_table("scan_folder_decision_events")
    op.drop_table("scan_folder_decisions")
