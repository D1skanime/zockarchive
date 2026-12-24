"""Store portable community learning evidence per catalog generation.

Revision ID: 0173_catalog_learning_evidence
Revises: 0172_provider_qualified_learning_links
"""

import sqlalchemy as sa
from alembic import op

revision = "0173_catalog_learning_evidence"
down_revision = "0172_provider_qualified_learning_links"
branch_labels = None
depends_on = None


def _timestamps() -> list[sa.Column]:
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


def _create_table_if_absent(name: str, *elements: object) -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(name):
        op.create_table(name, *elements)


def _create_index_if_absent(
    name: str, table_name: str, columns: list[str], *, unique: bool = False
) -> None:
    inspector = sa.inspect(op.get_bind())
    indexes = {index["name"] for index in inspector.get_indexes(table_name)}
    if name not in indexes:
        op.create_index(name, table_name, columns, unique=unique)


def _create_foreign_key_index_if_absent(
    name: str, table_name: str, columns: list[str]
) -> None:
    """Keep MariaDB from replacing an FK's auto-index during a wider unique key.

    MariaDB may attempt to retire an automatically named single-column FK
    index when a wider unique index starts with that column.  An explicit
    support index makes the following DDL safe on both fresh and partially
    migrated databases.
    """
    _create_index_if_absent(name, table_name, columns)


def upgrade() -> None:
    """Add generation-local declarative records without touching personal state."""
    inspector = sa.inspect(op.get_bind())
    generation_columns = {
        column["name"]
        for column in inspector.get_columns("metadata_catalog_generations")
    }
    if "community_projection_version" not in generation_columns:
        op.add_column(
            "metadata_catalog_generations",
            sa.Column(
                "community_projection_version",
                sa.Integer(),
                nullable=False,
                server_default="0",
            ),
        )
    _create_table_if_absent(
        "metadata_catalog_community_identity_links",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("identity_namespace", sa.String(120), nullable=False),
        sa.Column("identity_value", sa.String(255), nullable=False),
        sa.Column("platform_key", sa.String(120), nullable=False),
        sa.Column("provider_namespace", sa.String(120), nullable=False),
        sa.Column("provider_id", sa.String(255), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        *_timestamps(),
    )
    _create_foreign_key_index_if_absent(
        "idx_metadata_catalog_community_identity_generation",
        "metadata_catalog_community_identity_links",
        ["generation_id"],
    )
    _create_index_if_absent(
        "uq_metadata_catalog_community_identity_link",
        "metadata_catalog_community_identity_links",
        [
            "generation_id",
            "catalog_id",
            "identity_namespace",
            "identity_value",
            "platform_key",
            "provider_namespace",
            "provider_id",
        ],
        unique=True,
    )
    _create_index_if_absent(
        "idx_metadata_catalog_community_identity_lookup",
        "metadata_catalog_community_identity_links",
        ["generation_id", "platform_key", "provider_namespace", "provider_id"],
    )
    _create_table_if_absent(
        "metadata_catalog_community_evidence",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "identity_link_id",
            sa.Integer(),
            sa.ForeignKey(
                "metadata_catalog_community_identity_links.id", ondelete="CASCADE"
            ),
            nullable=False,
        ),
        sa.Column("evidence_key", sa.String(64), nullable=False),
        sa.Column("platform_key", sa.String(120), nullable=False),
        sa.Column("provider_namespace", sa.String(120), nullable=False),
        sa.Column("provider_id", sa.String(255), nullable=False),
        sa.Column("original_context", sa.JSON(), nullable=False),
        sa.Column("aliases", sa.JSON(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("valid_from", sa.String(40)),
        sa.Column("valid_until", sa.String(40)),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("retracted_evidence_key", sa.String(64)),
        sa.Column("conflict_reason", sa.String(400)),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_community_evidence",
        "metadata_catalog_community_evidence",
        ["generation_id", "evidence_key"],
        unique=True,
    )
    _create_index_if_absent(
        "idx_metadata_catalog_community_evidence_lookup",
        "metadata_catalog_community_evidence",
        ["generation_id", "platform_key", "provider_namespace", "state"],
    )


def downgrade() -> None:
    """Remove only community projection records, never personal learning data."""
    op.drop_table("metadata_catalog_community_evidence")
    op.drop_table("metadata_catalog_community_identity_links")
    with op.batch_alter_table("metadata_catalog_generations") as batch_op:
        batch_op.drop_column("community_projection_version")
