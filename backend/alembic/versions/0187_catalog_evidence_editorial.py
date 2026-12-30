"""Index safe community evidence and preserve editorial decisions.

Revision ID: 0187_catalog_evidence_editorial
Revises: 0186_catalog_conflict_member
"""

import sqlalchemy as sa
from alembic import op

revision = "0187_catalog_evidence_editorial"
down_revision = "0186_catalog_conflict_member"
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


def _generation():
    return sa.Column(
        "generation_id",
        sa.Integer(),
        sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
        nullable=False,
    )


def _evidence(primary=False):
    return sa.Column(
        "evidence_id",
        sa.Integer(),
        sa.ForeignKey("metadata_catalog_community_evidence.id", ondelete="CASCADE"),
        primary_key=primary,
        nullable=False,
    )


def upgrade():
    op.create_index(
        "idx_catalog_evidence_retraction_history",
        "metadata_catalog_community_evidence",
        ["retracted_evidence_key", "generation_id", "id"],
    )
    op.create_table(
        "metadata_catalog_evidence_index_builds",
        _generation(),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("cursor_id", sa.Integer(), nullable=False),
        sa.Column("processed", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("generation_id")
    )
    op.create_table(
        "metadata_catalog_evidence_index",
        sa.Column(
            "id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_community_evidence.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        _generation(),
        sa.Column("group_key", sa.String(64), nullable=False),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("platform", sa.String(120), nullable=False),
        sa.Column("provider", sa.String(120), nullable=False),
        sa.Column("evidence_state", sa.String(24), nullable=False),
        sa.Column("cat_provider", sa.Boolean(), nullable=False),
        sa.Column("cat_alias", sa.Boolean(), nullable=False),
        sa.Column("cat_region", sa.Boolean(), nullable=False),
        sa.Column("cat_edition", sa.Boolean(), nullable=False),
        sa.Column("cat_unknown", sa.Boolean(), nullable=False),
        sa.Column("valid_from", sa.String(40)),
        sa.Column("valid_until", sa.String(40)),
        sa.Column("validity_unknown", sa.Boolean(), nullable=False),
        sa.Column("retracted_evidence_key", sa.String(64)),
        sa.Column("source_namespace", sa.String(120)),
        sa.Column("source_release", sa.String(120)),
        sa.Column("review_reference_known", sa.Boolean(), nullable=False),
        sa.Column("language", sa.String(35)),
        sa.Column("region", sa.String(120)),
        sa.Column("independence_key", sa.String(64)),
        *_timestamps()
    )
    for name, columns in (
        ("idx_catalog_evidence_index_page", ["generation_id", "id"]),
        ("idx_catalog_evidence_cat_provider", ["generation_id", "cat_provider", "id"]),
        ("idx_catalog_evidence_cat_alias", ["generation_id", "cat_alias", "id"]),
        ("idx_catalog_evidence_cat_region", ["generation_id", "cat_region", "id"]),
        ("idx_catalog_evidence_cat_edition", ["generation_id", "cat_edition", "id"]),
        ("idx_catalog_evidence_cat_unknown", ["generation_id", "cat_unknown", "id"]),
        ("idx_catalog_evidence_index_catalog", ["generation_id", "catalog_id", "id"]),
        (
            "idx_catalog_evidence_index_platform",
            ["generation_id", "platform", "provider", "id"],
        ),
        (
            "idx_catalog_evidence_index_source",
            ["generation_id", "source_namespace", "id"],
        ),
        ("idx_catalog_evidence_index_language", ["generation_id", "language", "id"]),
        ("idx_catalog_evidence_index_region", ["generation_id", "region", "id"]),
        ("idx_catalog_evidence_index_state", ["generation_id", "evidence_state", "id"]),
        (
            "idx_catalog_evidence_index_validity",
            ["generation_id", "valid_from", "valid_until", "id"],
        ),
        (
            "idx_catalog_evidence_retracted",
            ["generation_id", "retracted_evidence_key", "id"],
        ),
    ):
        op.create_index(name, "metadata_catalog_evidence_index", columns)
    op.create_table(
        "metadata_catalog_evidence_groups",
        _generation(),
        sa.Column("group_key", sa.String(64), nullable=False),
        sa.Column("independent_count", sa.Integer(), nullable=False),
        sa.Column("unknown_count", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("generation_id", "group_key")
    )
    op.create_table(
        "metadata_catalog_evidence_independent_sources",
        _generation(),
        sa.Column("group_key", sa.String(64), nullable=False),
        sa.Column("independence_key", sa.String(64), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("generation_id", "group_key", "independence_key")
    )
    op.create_table(
        "metadata_catalog_evidence_reviews",
        _evidence(primary=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        *_timestamps()
    )
    op.create_index(
        "idx_catalog_evidence_review_status",
        "metadata_catalog_evidence_reviews",
        ["status", "evidence_id"],
    )
    op.create_table(
        "metadata_catalog_evidence_review_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        _evidence(),
        sa.Column(
            "actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")
        ),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        *_timestamps()
    )
    op.create_index(
        "uq_catalog_evidence_review_revision",
        "metadata_catalog_evidence_review_events",
        ["evidence_id", "revision"],
        unique=True,
    )


def downgrade():
    op.drop_table("metadata_catalog_evidence_review_events")
    op.drop_table("metadata_catalog_evidence_reviews")
    op.drop_table("metadata_catalog_evidence_independent_sources")
    op.drop_table("metadata_catalog_evidence_groups")
    op.drop_table("metadata_catalog_evidence_index")
    op.drop_table("metadata_catalog_evidence_index_builds")
    op.drop_index(
        "idx_catalog_evidence_retraction_history",
        table_name="metadata_catalog_community_evidence",
    )
