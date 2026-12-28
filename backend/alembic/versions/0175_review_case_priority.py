"""Add indexed qualitative review ordering.

Revision ID: 0175_review_case_priority
Revises: 0174_intelligence_review_cases
"""

import sqlalchemy as sa
from alembic import op

revision = "0175_review_case_priority"
down_revision = "0174_intelligence_review_cases"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_review_day_case_time",
        "intelligence_review_observation_days",
        ["case_id", "observed_day", "model_version"],
    )
    op.create_index(
        "ix_review_day_model_time",
        "intelligence_review_observation_days",
        ["model_version", "observed_day", "case_id"],
    )
    op.add_column(
        "intelligence_review_cases",
        sa.Column(
            "evidence_complete", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )
    op.create_table(
        "intelligence_review_case_evidence",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "case_id",
            sa.Integer(),
            sa.ForeignKey("intelligence_review_cases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_id", sa.Integer(), nullable=False),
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
        sa.UniqueConstraint("case_id", "event_id", name="uq_review_case_evidence"),
    )
    op.create_index(
        "ix_review_case_evidence_event",
        "intelligence_review_case_evidence",
        ["event_id", "case_id"],
    )
    op.add_column(
        "intelligence_review_cases",
        sa.Column(
            "problem_group", sa.String(64), nullable=False, server_default="unavailable"
        ),
    )
    op.add_column(
        "intelligence_review_cases",
        sa.Column(
            "candidate_state",
            sa.String(24),
            nullable=False,
            server_default="unavailable",
        ),
    )
    op.add_column(
        "intelligence_review_cases",
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index(
        "ix_review_case_priority",
        "intelligence_review_cases",
        ["priority", "last_observed_at", "id"],
    )


def downgrade():
    op.drop_index(
        "ix_review_day_model_time", table_name="intelligence_review_observation_days"
    )
    op.drop_index(
        "ix_review_day_case_time", table_name="intelligence_review_observation_days"
    )
    op.drop_table("intelligence_review_case_evidence")
    op.drop_column("intelligence_review_cases", "evidence_complete")
    op.drop_index("ix_review_case_priority", table_name="intelligence_review_cases")
    op.drop_column("intelligence_review_cases", "priority")
    op.drop_column("intelligence_review_cases", "candidate_state")
    op.drop_column("intelligence_review_cases", "problem_group")
