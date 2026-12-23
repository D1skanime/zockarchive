"""Create independent local metadata catalog storage.

Revision ID: 0169_metadata_catalog_foundation
Revises: 0168_download_preparation_classification
"""

import sqlalchemy as sa
from alembic import op

revision = "0169_metadata_catalog_foundation"
down_revision = "0168_download_preparation_classification"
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
    """Create a catalog table or reject a partial table from an interrupted run."""
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(name):
        op.create_table(name, *elements)
        return
    required_columns = {
        column.name for column in elements if isinstance(column, sa.Column)
    }
    actual_columns = {column["name"] for column in inspector.get_columns(name)}
    missing_columns = required_columns - actual_columns
    if missing_columns:
        raise RuntimeError(
            f"catalog migration found incomplete {name}: missing {sorted(missing_columns)}"
        )


def _create_index_if_absent(
    name: str, table_name: str, columns: list[str], *, unique: bool = False
) -> None:
    """Finish an interrupted index step, but never accept a conflicting index."""
    inspector = sa.inspect(op.get_bind())
    indexes = {
        index["name"]: (index.get("column_names") or [], bool(index.get("unique")))
        for index in inspector.get_indexes(table_name)
    }
    indexes.update(
        {
            constraint["name"]: (constraint.get("column_names") or [], True)
            for constraint in inspector.get_unique_constraints(table_name)
            if constraint.get("name")
        }
    )
    existing = indexes.get(name)
    if existing is None:
        op.create_index(name, table_name, columns, unique=unique)
        return
    if existing != (columns, unique):
        raise RuntimeError(f"catalog migration found conflicting index {name}")


def _exclusive_target_constraint(name: str) -> tuple[sa.CheckConstraint, ...]:
    """Keep portable target checks where the server accepts FK-column checks.

    MariaDB rejects checks that reference these foreign-key columns. Handler
    validation remains the mutation authority there, while PostgreSQL and SQLite
    retain the database invariant.
    """
    if op.get_bind().dialect.name in {"mariadb", "mysql"}:
        return ()
    return (
        sa.CheckConstraint(
            "(rom_id IS NOT NULL AND component_id IS NULL) OR "
            "(rom_id IS NULL AND component_id IS NOT NULL)",
            name=name,
        ),
    )


def upgrade() -> None:
    _create_table_if_absent(
        "metadata_catalog_releases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("release_id", sa.String(120), nullable=False),
        sa.Column("schema_version", sa.String(32), nullable=False),
        sa.Column("release_sequence", sa.Integer(), nullable=False),
        sa.Column("manifest_digest", sa.String(128), nullable=False),
        sa.Column("trust_level", sa.String(16), nullable=False),
        sa.Column("source_label", sa.String(400), nullable=False),
        sa.Column("is_delta", sa.Boolean(), nullable=False),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_release",
        "metadata_catalog_releases",
        ["namespace", "release_id"],
        unique=True,
    )
    _create_table_if_absent(
        "metadata_catalog_generations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "release_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_releases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("manifest_digest", sa.String(128), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("entry_count", sa.Integer(), nullable=False),
        sa.Column("activated_at", sa.String(40)),
        sa.Column("failure_reason", sa.String(1000)),
        *_timestamps(),
    )
    _create_index_if_absent(
        "idx_metadata_catalog_generation_state",
        "metadata_catalog_generations",
        ["state", "release_id"],
    )
    _create_index_if_absent(
        "uq_metadata_catalog_generation_digest",
        "metadata_catalog_generations",
        ["release_id", "manifest_digest"],
        unique=True,
    )
    _create_table_if_absent(
        "metadata_catalog_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "generation_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_generations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("title", sa.String(700), nullable=False),
        sa.Column("platform_key", sa.String(120)),
        sa.Column("variant", sa.JSON(), nullable=False),
        sa.Column("aliases", sa.JSON(), nullable=False),
        sa.Column("fields", sa.JSON(), nullable=False),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_entry",
        "metadata_catalog_entries",
        ["generation_id", "catalog_id"],
        unique=True,
    )
    _create_index_if_absent(
        "idx_metadata_catalog_entry_platform",
        "metadata_catalog_entries",
        ["generation_id", "platform_key"],
    )
    _create_table_if_absent(
        "metadata_catalog_identifiers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "entry_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("value", sa.String(255), nullable=False),
        sa.Column("platform_key", sa.String(120)),
        sa.Column("context", sa.String(255), nullable=False),
        *_timestamps(),
    )
    _create_index_if_absent(
        "idx_metadata_catalog_identifier_lookup",
        "metadata_catalog_identifiers",
        ["namespace", "value", "platform_key"],
    )
    _create_index_if_absent(
        "uq_metadata_catalog_identifier",
        "metadata_catalog_identifiers",
        ["entry_id", "namespace", "value", "context"],
        unique=True,
    )
    _create_table_if_absent(
        "metadata_catalog_localized_texts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "entry_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("field", sa.String(64), nullable=False),
        sa.Column("locale", sa.String(35), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_text",
        "metadata_catalog_localized_texts",
        ["entry_id", "field", "locale"],
        unique=True,
    )
    _create_table_if_absent(
        "metadata_catalog_relationships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "entry_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_entries.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("target_catalog_id", sa.String(64), nullable=False),
        sa.Column("relation", sa.String(64), nullable=False),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_relationship",
        "metadata_catalog_relationships",
        ["entry_id", "target_catalog_id", "relation"],
        unique=True,
    )
    _create_table_if_absent(
        "metadata_catalog_local_links",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("rom_id", sa.Integer(), sa.ForeignKey("roms.id", ondelete="CASCADE")),
        sa.Column(
            "component_id",
            sa.Integer(),
            sa.ForeignKey("rom_components.id", ondelete="CASCADE"),
        ),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("source", sa.String(64), nullable=False),
        sa.Column("expected_version", sa.Integer()),
        *_exclusive_target_constraint("ck_metadata_catalog_link_one_target"),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_rom_link",
        "metadata_catalog_local_links",
        ["rom_id"],
        unique=True,
    )
    _create_index_if_absent(
        "uq_metadata_catalog_component_link",
        "metadata_catalog_local_links",
        ["component_id"],
        unique=True,
    )
    _create_table_if_absent(
        "metadata_catalog_curation_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("namespace", sa.String(120), nullable=False),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column(
            "rom_id", sa.Integer(), sa.ForeignKey("roms.id", ondelete="SET NULL")
        ),
        sa.Column(
            "component_id",
            sa.Integer(),
            sa.ForeignKey("rom_components.id", ondelete="SET NULL"),
        ),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("source_label", sa.String(400), nullable=False),
        *_exclusive_target_constraint("ck_metadata_catalog_draft_one_target"),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_draft_catalog",
        "metadata_catalog_curation_drafts",
        ["namespace", "catalog_id"],
        unique=True,
    )
    _create_table_if_absent(
        "metadata_catalog_curation_fields",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "draft_id",
            sa.Integer(),
            sa.ForeignKey("metadata_catalog_curation_drafts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("field", sa.String(64), nullable=False),
        sa.Column("locale", sa.String(35), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.Column("rights_confirmed", sa.Boolean(), nullable=False),
        *_timestamps(),
    )
    _create_index_if_absent(
        "uq_metadata_catalog_draft_field",
        "metadata_catalog_curation_fields",
        ["draft_id", "field", "locale"],
        unique=True,
    )


def downgrade() -> None:
    for table in (
        "metadata_catalog_curation_fields",
        "metadata_catalog_curation_drafts",
        "metadata_catalog_local_links",
        "metadata_catalog_relationships",
        "metadata_catalog_localized_texts",
        "metadata_catalog_identifiers",
        "metadata_catalog_entries",
        "metadata_catalog_generations",
        "metadata_catalog_releases",
    ):
        op.drop_table(table)
