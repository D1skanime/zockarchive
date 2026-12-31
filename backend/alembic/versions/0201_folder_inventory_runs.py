"""Add durable, mapping-bound folder inventory checkpoints.

Revision ID: 0201_folder_inventory_runs
Revises: 0200_scan_folder_decisions
"""

import sqlalchemy as sa
from alembic import op

revision = "0201_folder_inventory_runs"
down_revision = "0200_scan_folder_decisions"
branch_labels = None
depends_on = None


def timestamps():
    return [
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), nullable=False),
    ]


def upgrade():
    quota = op.create_table(
        "folder_inventory_quota",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("used_rows", sa.BigInteger(), nullable=False),
        *timestamps(),
    )
    op.bulk_insert(
        quota,
        [
            {
                "id": 1,
                "used_rows": 0,
                "created_at": sa.func.now(),
                "updated_at": sa.func.now(),
            }
        ],
        multiinsert=False,
    )
    op.create_table(
        "folder_inventory_runs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("mapping_id", sa.Integer(), nullable=False),
        sa.Column("mapping_revision", sa.Integer(), nullable=False),
        sa.Column("binding_digest", sa.String(64), nullable=False),
        sa.Column("scope", sa.String(700), nullable=False),
        sa.Column("classifier_version", sa.Integer(), nullable=False),
        sa.Column(
            "decision_watermark", sa.BigInteger(), nullable=False, server_default="0"
        ),
        sa.Column("baseline_run_id", sa.String(64)),
        sa.Column("baseline_generation", sa.Integer()),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("generation", sa.Integer(), nullable=False),
        sa.Column("entry_count", sa.BigInteger(), nullable=False),
        sa.Column("item_count", sa.BigInteger(), nullable=False),
        sa.Column("complete", sa.Boolean(), nullable=False),
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=False),
        *timestamps(),
    )
    op.create_index(
        "ix_folder_inventory_runs_expires_at", "folder_inventory_runs", ["expires_at"]
    )
    op.create_index(
        "ix_folder_inventory_actor_mapping",
        "folder_inventory_runs",
        ["actor_id", "mapping_id", "expires_at"],
    )
    op.create_table(
        "folder_inventory_work",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("run_id", sa.String(64), nullable=False),
        sa.Column("relative_path", sa.String(700), nullable=False),
        sa.Column("path_digest", sa.String(64), nullable=False),
        sa.Column("parent_digest", sa.String(64)),
        sa.Column("state", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("cursor", sa.BigInteger(), nullable=False),
        sa.Column("signature", sa.Text()),
        sa.Column("observed_digest", sa.String(64)),
        sa.Column("subtree_digest", sa.String(64)),
        sa.Column("subtree_entries", sa.BigInteger()),
        sa.Column("classification", sa.String(32)),
        sa.Column("reason", sa.String(80)),
        sa.Column("decision_context", sa.Text()),
        sa.Column(
            "choice_pending", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("installer_count", sa.BigInteger()),
        sa.Column("payload_count", sa.BigInteger()),
        *timestamps(),
        sa.UniqueConstraint(
            "run_id", "path_digest", name="uq_folder_inventory_run_path"
        ),
    )
    op.create_index(
        "ix_folder_inventory_work_queue",
        "folder_inventory_work",
        ["run_id", "status", "id"],
    )
    op.create_index(
        "ix_folder_inventory_work_parent",
        "folder_inventory_work",
        ["run_id", "parent_digest", "status"],
    )
    op.create_index(
        "ix_folder_inventory_work_choice_pending",
        "folder_inventory_work",
        ["run_id", "choice_pending", "id"],
    )
    op.create_index(
        "ix_folder_inventory_work_fingerprint",
        "folder_inventory_work",
        ["run_id", "parent_digest", "path_digest"],
    )
    op.create_table(
        "folder_inventory_observations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("work_id", sa.Integer(), nullable=False),
        sa.Column("relative_path", sa.String(700), nullable=False),
        sa.Column("path_digest", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        *timestamps(),
        sa.UniqueConstraint(
            "work_id", "path_digest", name="uq_folder_inventory_observation"
        ),
    )
    op.create_index(
        "ix_folder_inventory_observation_page",
        "folder_inventory_observations",
        ["work_id", "id"],
    )


def downgrade():
    op.drop_table("folder_inventory_observations")
    op.drop_table("folder_inventory_work")
    op.drop_table("folder_inventory_runs")
    op.drop_table("folder_inventory_quota")
