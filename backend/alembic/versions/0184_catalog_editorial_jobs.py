"""Store revision-guarded editorial jobs, tasks and item outcomes.

Revision ID: 0184_catalog_editorial_jobs
Revises: 0183_catalog_edit_selection
"""

import sqlalchemy as sa
from alembic import op

revision = "0184_catalog_editorial_jobs"
down_revision = "0183_catalog_edit_selection"
branch_labels = None
depends_on = None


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


def upgrade():
    op.create_table(
        "metadata_catalog_editorial_jobs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "selection_id",
            sa.String(36),
            sa.ForeignKey(
                "metadata_catalog_editorial_selections.id", ondelete="CASCADE"
            ),
            nullable=False,
        ),
        sa.Column(
            "actor_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("selection_revision", sa.Integer(), nullable=False),
        sa.Column("preview_attempt", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("cursor_id", sa.Integer(), nullable=False),
        sa.Column("cursor_key", sa.String(80), nullable=False),
        sa.Column("lease_token", sa.String(36)),
        sa.Column("total_count", sa.Integer(), nullable=False),
        sa.Column("processed_count", sa.Integer(), nullable=False),
        sa.Column("validation_processed", sa.Integer(), nullable=False),
        sa.Column("applied_count", sa.Integer(), nullable=False),
        sa.Column("conflict_count", sa.Integer(), nullable=False),
        sa.Column("excluded_count", sa.Integer(), nullable=False),
        sa.Column("undo_processed", sa.Integer(), nullable=False),
        sa.Column("undo_conflicts", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(64)),
        sa.Column("failed_stage", sa.String(24)),
        *_timestamps()
    )
    op.create_index(
        "uq_catalog_job_preview",
        "metadata_catalog_editorial_jobs",
        ["selection_id", "preview_attempt"],
        unique=True,
    )
    op.create_index(
        "idx_catalog_job_actor", "metadata_catalog_editorial_jobs", ["actor_id", "id"]
    )
    op.create_table(
        "metadata_catalog_editorial_tasks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "job_id",
            sa.String(36),
            sa.ForeignKey("metadata_catalog_editorial_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_key", sa.String(80), nullable=False),
        sa.Column("source_revision", sa.Integer(), nullable=False),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("generation_id", sa.Integer(), nullable=False),
        sa.Column("target", sa.String(24), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("locale", sa.String(35)),
        sa.Column(
            "actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")
        ),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        *_timestamps()
    )
    op.create_index(
        "uq_catalog_task_job_source",
        "metadata_catalog_editorial_tasks",
        ["job_id", "source_key"],
        unique=True,
    )
    op.create_table(
        "metadata_catalog_editorial_job_results",
        sa.Column(
            "job_id",
            sa.String(36),
            sa.ForeignKey("metadata_catalog_editorial_jobs.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("source_key", sa.String(80), primary_key=True),
        sa.Column("source_label", sa.String(160), nullable=False),
        sa.Column("expected_revision", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("reason", sa.String(64)),
        sa.Column(
            "task_id",
            sa.String(36),
            sa.ForeignKey("metadata_catalog_editorial_tasks.id", ondelete="SET NULL"),
        ),
        sa.Column("task_revision", sa.Integer()),
        sa.Column("undo_outcome", sa.String(32)),
        *_timestamps()
    )
    op.create_table(
        "metadata_catalog_editorial_job_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "job_id",
            sa.String(36),
            sa.ForeignKey("metadata_catalog_editorial_jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")
        ),
        sa.Column("action", sa.String(32), nullable=False),
        *_timestamps()
    )
    op.create_index(
        "idx_catalog_job_events",
        "metadata_catalog_editorial_job_events",
        ["job_id", "id"],
    )


def downgrade():
    op.drop_table("metadata_catalog_editorial_job_events")
    op.drop_table("metadata_catalog_editorial_job_results")
    op.drop_table("metadata_catalog_editorial_tasks")
    op.drop_table("metadata_catalog_editorial_jobs")
