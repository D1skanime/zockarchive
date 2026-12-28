"""Create durable scan review projections.

Revision ID: 0174_intelligence_review_cases
Revises: 0173_catalog_learning_evidence
"""

import sqlalchemy as sa
from alembic import op

revision = "0174_intelligence_review_cases"
down_revision = "0173_catalog_learning_evidence"
branch_labels = None
depends_on = None


def timestamps():
    return [
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    ]


def upgrade():
    op.create_index(
        "idx_metadata_learning_event_rom_state",
        "metadata_learning_events",
        ["rom_id", "is_active", "kind"],
    )
    op.add_column(
        "scan_operation_items",
        sa.Column(
            "review_enqueue_failed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "scan_operation_items",
        sa.Column(
            "review_failure_version", sa.Integer(), nullable=False, server_default="0"
        ),
    )
    op.add_column(
        "scan_operation_items", sa.Column("review_failure_digest", sa.String(64))
    )
    op.add_column(
        "scan_operation_items", sa.Column("review_failure_attempt", sa.String(36))
    )
    op.add_column(
        "scan_operation_items",
        sa.Column("review_failure_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "ix_scan_review_enqueue_failed",
        "scan_operation_items",
        ["review_enqueue_failed", "id"],
    )
    op.create_table(
        "intelligence_review_recovery",
        sa.Column("scan_item_id", sa.Integer(), primary_key=True),
        sa.Column("failure_version", sa.Integer(), nullable=False),
        sa.Column("outcome", sa.String(32), nullable=False),
        *timestamps(),
    )
    op.create_table(
        "intelligence_review_outbox",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("operation_id", sa.String(36), nullable=False),
        sa.Column("attempt_id", sa.String(36), nullable=False),
        sa.Column("mapping_id", sa.Integer(), nullable=False),
        sa.Column("rom_id", sa.Integer(), nullable=False),
        sa.Column("facts", sa.JSON(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("failure_code", sa.String(64)),
        *timestamps(),
    )
    op.create_index(
        "ix_review_outbox_pending", "intelligence_review_outbox", ["processed", "id"]
    )
    op.create_table(
        "intelligence_review_generation",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("processed_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "unrecoverable_total", sa.Integer(), nullable=False, server_default="0"
        ),
        sa.Column(
            "authority_version", sa.Integer(), nullable=False, server_default="0"
        ),
        sa.Column("authority_cursor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "authority_complete",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        *timestamps(),
    )
    op.execute(
        "INSERT INTO intelligence_review_generation (id, revision) VALUES (1, 0)"
    )
    op.create_table(
        "intelligence_review_cases",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "mapping_id",
            sa.Integer(),
            sa.ForeignKey("platform_storage_mappings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "rom_id",
            sa.Integer(),
            sa.ForeignKey("roms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "platform_id",
            sa.Integer(),
            sa.ForeignKey("platforms.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("model_version", sa.String(64)),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("last_observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_outbox_id", sa.Integer(), nullable=False),
        sa.Column("decision", sa.JSON(), nullable=False),
        sa.UniqueConstraint("mapping_id", "rom_id", name="uq_review_case_game"),
        *timestamps(),
    )
    op.create_index(
        "ix_review_case_platform_status",
        "intelligence_review_cases",
        ["platform_id", "status", "id"],
    )
    op.create_index(
        "ix_review_case_updated",
        "intelligence_review_cases",
        ["last_observed_at", "id"],
    )
    op.create_index(
        "ix_review_case_model", "intelligence_review_cases", ["model_version", "id"]
    )
    op.create_table(
        "intelligence_review_observation_days",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "case_id",
            sa.Integer(),
            sa.ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("observed_day", sa.Date(), nullable=False),
        sa.Column("model_version", sa.String(64), nullable=False, server_default=""),
        sa.Column("group_digest", sa.String(64), nullable=False),
        sa.Column("group_facts", sa.JSON(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.UniqueConstraint(
            "case_id",
            "observed_day",
            "model_version",
            "group_digest",
            name="uq_review_observation_day",
        ),
        *timestamps(),
    )
    op.create_index(
        "ix_review_day_time_model",
        "intelligence_review_observation_days",
        ["observed_day", "model_version", "case_id"],
    )
    op.create_table(
        "intelligence_review_observations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "case_id",
            sa.Integer(),
            sa.ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("operation_id", sa.String(36), nullable=False),
        sa.Column("attempt_id", sa.String(36), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("facts_digest", sa.String(64), nullable=False),
        sa.Column("model_version", sa.String(64)),
        sa.Column("facts", sa.JSON(), nullable=False),
        sa.Column("compacted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint(
            "operation_id",
            "attempt_id",
            "case_id",
            "facts_digest",
            name="uq_review_observation_scan",
        ),
        *timestamps(),
    )
    op.create_index(
        "ix_review_observation_compaction",
        "intelligence_review_observations",
        ["compacted", "observed_at", "id"],
    )
    op.create_index(
        "ix_review_observation_case_time",
        "intelligence_review_observations",
        ["case_id", "observed_at", "id"],
    )
    op.create_index(
        "ix_review_observation_model_time",
        "intelligence_review_observations",
        ["model_version", "observed_at", "case_id"],
    )


def downgrade():
    op.drop_index(
        "idx_metadata_learning_event_rom_state", table_name="metadata_learning_events"
    )
    op.drop_index("ix_scan_review_enqueue_failed", table_name="scan_operation_items")
    op.drop_column("scan_operation_items", "review_failure_at")
    op.drop_column("scan_operation_items", "review_failure_attempt")
    op.drop_column("scan_operation_items", "review_failure_digest")
    op.drop_column("scan_operation_items", "review_failure_version")
    op.drop_column("scan_operation_items", "review_enqueue_failed")
    op.drop_table("intelligence_review_recovery")
    op.drop_table("intelligence_review_outbox")
    op.drop_table("intelligence_review_observations")
    op.drop_table("intelligence_review_observation_days")
    op.drop_table("intelligence_review_cases")
    op.drop_table("intelligence_review_generation")
