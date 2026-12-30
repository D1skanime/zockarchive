"""Store private publication jobs and bounded prepared shards.

Revision ID: 0196_catalog_publications
Revises: 0195_catalog_package_selection_revision
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.mysql import MEDIUMTEXT

revision = "0196_catalog_publications"
down_revision = "0195_catalog_package_selection_revision"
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
    op.create_table(
        "metadata_catalog_publications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "actor_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("credential_id", sa.Integer()),
        sa.Column(
            "selection_id",
            sa.String(36),
            sa.ForeignKey(
                "metadata_catalog_editorial_selections.id", ondelete="CASCADE"
            ),
            nullable=False,
        ),
        sa.Column("selection_revision", sa.Integer(), nullable=False),
        sa.Column("preview_attempt", sa.Integer(), nullable=False),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("projection_version", sa.Integer(), nullable=False),
        sa.Column("global_projection_revision", sa.Integer(), nullable=False),
        sa.Column("namespace_revision", sa.Integer(), nullable=False),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("base_manifest_digest", sa.String(64), nullable=False),
        sa.Column("base_public_confirmed", sa.Boolean(), nullable=False),
        sa.Column("release_id", sa.String(120), nullable=False),
        sa.Column("release_sequence", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(24), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("evidence_id", sa.Integer()),
        sa.Column("evidence_revision", sa.Integer()),
        sa.Column("evidence_review_revision", sa.Integer()),
        sa.Column("evidence_key", sa.String(64)),
        sa.Column("preview_counts", sa.JSON(), nullable=False),
        sa.Column("processed", sa.Integer(), nullable=False),
        sa.Column("included", sa.Integer(), nullable=False),
        sa.Column("manifest", sa.Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb")),
        sa.Column("error_code", sa.String(64)),
        sa.Column("lease_token", sa.String(36)),
        *timestamps(),
    )
    op.create_index(
        "idx_catalog_publication_release",
        "metadata_catalog_publications",
        ["namespace", "release_id", "state"],
    )
    op.create_index(
        "uq_catalog_publication_selection_attempt",
        "metadata_catalog_publications",
        ["selection_id", "preview_attempt"],
        unique=True,
    )
    op.create_index(
        "idx_catalog_publication_actor_page",
        "metadata_catalog_publications",
        ["actor_id", "id"],
    )
    op.create_index(
        "idx_catalog_publication_history",
        "metadata_catalog_publications",
        ["actor_id", "namespace", "created_at", "id"],
    )
    op.create_table(
        "metadata_catalog_publication_changes",
        sa.Column(
            "publication_id",
            sa.String(36),
            sa.ForeignKey("metadata_catalog_publications.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("field_id", sa.Integer(), primary_key=True),
        sa.Column("field_revision", sa.Integer(), nullable=False),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("field_name", sa.String(64), nullable=False),
        sa.Column("locale", sa.String(35), nullable=False),
        sa.Column("platform", sa.String(120)),
        sa.Column("outcome", sa.String(32), nullable=False),
        sa.Column("valid_until", sa.String(40)),
        sa.Column(
            "old_value", sa.Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb")
        ),
        sa.Column(
            "proposed_value", sa.Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb")
        ),
        *timestamps(),
    )
    for name, columns in (
        (
            "idx_catalog_publication_change_outcome",
            ["publication_id", "outcome", "field_id"],
        ),
        (
            "idx_catalog_publication_change_field",
            ["publication_id", "field_name", "locale", "field_id"],
        ),
        (
            "idx_catalog_publication_change_platform",
            ["publication_id", "platform", "field_id"],
        ),
    ):
        op.create_index(name, "metadata_catalog_publication_changes", columns)
    op.create_table(
        "metadata_catalog_publication_shards",
        sa.Column(
            "publication_id",
            sa.String(36),
            sa.ForeignKey("metadata_catalog_publications.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("ordinal", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("entry_count", sa.Integer(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("content", sa.LargeBinary(4 * 1024 * 1024), nullable=False),
        *timestamps(),
    )


def downgrade():
    op.drop_table("metadata_catalog_publication_shards")
    op.drop_table("metadata_catalog_publication_changes")
    op.drop_table("metadata_catalog_publications")
