"""Allow simultaneous provider-qualified metadata-learning links.

The learning event ledger is durable. Links and candidates are projections of
that ledger, so this upgrade may refresh their state but must never discard
either the ledger or a materialized link row. MariaDB can bind a foreign key
to the legacy context key, therefore the provider-qualified replacement is
created before that prefix is retired.

Revision ID: 0172_provider_qualified_learning_links
Revises: 0171_owned_media_selection_pending
"""

import sqlalchemy as sa
from alembic import op

revision = "0172_provider_qualified_learning_links"
down_revision = "0171_owned_media_selection_pending"
branch_labels = None
depends_on = None

_LINKS = "metadata_learning_links"
_EVENTS = "metadata_learning_events"
_CANDIDATES = "metadata_learning_candidates"
_TOKENS = "metadata_learning_candidate_tokens"
_LEGACY_LINK_KEY = "uq_metadata_learning_link_context"
_TARGET_LINK_KEY = "uq_metadata_learning_link_target"
_LEGACY_LINK_FK_INDEX = "ix_metadata_learning_link_context_fk"
_TARGET_CANDIDATE_KEY = "uq_metadata_learning_candidate_target"
_LEGACY_LINK_COLUMNS = ("platform_id", "source_context")
_TARGET_LINK_COLUMNS = (*_LEGACY_LINK_COLUMNS, "provider", "provider_id")
_TARGET_CANDIDATE_COLUMNS = (*_TARGET_LINK_COLUMNS,)


def _active_confirmation_predicate(alias: str) -> str:
    """Return portable SQL for confirmations without a recorded withdrawal."""
    return (
        f"{alias}.kind = 'confirm' AND {alias}.is_active IS TRUE "  # nosec B608
        f"AND {alias}.target_provider IS NOT NULL AND {alias}.target_id IS NOT NULL "
        f"AND NOT EXISTS (SELECT 1 FROM {_EVENTS} withdrawn "
        f"WHERE withdrawn.kind = 'retract' "
        f"AND withdrawn.retracted_event_id = {alias}.id)"
    )


def _schema_objects(table_name: str) -> dict[str, tuple[tuple[str, ...], bool]]:
    """Read named keys by shape because MariaDB autocommits each DDL statement."""
    inspector = sa.inspect(op.get_bind())
    objects: dict[str, tuple[tuple[str, ...], bool]] = {}
    for index in inspector.get_indexes(table_name):
        name = index.get("name")
        if name:
            objects[name] = (tuple(index["column_names"]), bool(index.get("unique")))
    for constraint in inspector.get_unique_constraints(table_name):
        name = constraint.get("name")
        if name:
            objects[name] = (tuple(constraint["column_names"]), True)
    return objects


def _key_present(name: str, table_name: str, columns: tuple[str, ...]) -> bool:
    """Require the expected name and shape instead of accepting stale partial DDL."""
    key = _schema_objects(table_name).get(name)
    if key is None:
        return False
    actual_columns, is_unique = key
    if actual_columns != columns or not is_unique:
        raise RuntimeError(
            f"{table_name}.{name} exists with an incompatible definition; "
            "manual schema repair is required before this migration can continue"
        )
    return True


def _index_present(
    name: str, table_name: str, columns: tuple[str, ...], *, unique: bool
) -> bool:
    """Return whether a named index has the required shape and uniqueness."""
    key = _schema_objects(table_name).get(name)
    if key is None:
        return False
    actual_columns, is_unique = key
    if actual_columns != columns or is_unique != unique:
        raise RuntimeError(
            f"{table_name}.{name} exists with an incompatible definition; "
            "manual schema repair is required before this migration can continue"
        )
    return True


def _ensure_unique_key(name: str, table_name: str, columns: tuple[str, ...]) -> None:
    """Create a named unique key once, including after an interrupted upgrade."""
    if not _key_present(name, table_name, columns):
        op.create_unique_constraint(name, table_name, list(columns))


def _ensure_unique_index(name: str, table_name: str, columns: tuple[str, ...]) -> None:
    """Create the candidate lookup index in its original index form."""
    if not _key_present(name, table_name, columns):
        op.create_index(name, table_name, list(columns), unique=True)


def _ensure_foreign_key_index() -> None:
    """Keep MariaDB's existing FK index valid while replacing the old unique key.

    MariaDB selected the old two-column unique key to support an existing FK on
    this table.  A longer replacement unique key is not sufficient for an
    in-place `DROP INDEX` on all MariaDB versions.  This explicitly named,
    non-unique index has the legacy shape, so it can take over that FK before
    the obsolete uniqueness rule is retired.
    """
    if not _index_present(
        _LEGACY_LINK_FK_INDEX, _LINKS, _LEGACY_LINK_COLUMNS, unique=False
    ):
        op.create_index(
            _LEGACY_LINK_FK_INDEX, _LINKS, list(_LEGACY_LINK_COLUMNS), unique=False
        )


def _replace_legacy_link_key() -> None:
    """Transition the context key without ever removing its FK-capable prefix.

    The explicit legacy-shape supporting index is created after the new unique
    target and before the old key is removed.  This order survives MariaDB's
    autocommitted DDL boundaries and is safe to retry after an interrupted
    upgrade.
    """
    _ensure_unique_key(_TARGET_LINK_KEY, _LINKS, _TARGET_LINK_COLUMNS)
    _ensure_foreign_key_index()
    if _key_present(_LEGACY_LINK_KEY, _LINKS, _LEGACY_LINK_COLUMNS):
        op.drop_constraint(_LEGACY_LINK_KEY, _LINKS, type_="unique")


def _refresh_link_projection() -> None:
    """Deactivate stale links and add current targets without deleting link rows."""
    active = _active_confirmation_predicate("event")
    newer = _active_confirmation_predicate("newer")
    current_target = f"""
        {active}
        AND event.platform_id = link.platform_id
        AND event.source_context = link.source_context
        AND event.target_provider = link.provider
        AND event.target_id = link.provider_id
    """
    op.execute(sa.text(f"""
            UPDATE {_LINKS} link
            SET is_active = CASE WHEN EXISTS (
                    SELECT 1 FROM {_EVENTS} event WHERE {current_target}
                ) THEN TRUE ELSE FALSE END,
                event_id = COALESCE((
                    SELECT MAX(event.id) FROM {_EVENTS} event
                    WHERE {current_target}
                ), link.event_id),
                updated_at = CURRENT_TIMESTAMP
            """))  # nosec B608
    op.execute(sa.text(f"""
            INSERT INTO {_LINKS}
                (platform_id, source_context, provider, provider_id, event_id,
                 is_active, explanation, created_at, updated_at)
            SELECT event.platform_id, event.source_context, event.target_provider,
                   event.target_id, event.id, TRUE, 'learned_from_correction',
                   CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            FROM {_EVENTS} event
            WHERE {active}
              AND NOT EXISTS (
                  SELECT 1 FROM {_EVENTS} newer
                  WHERE {newer}
                    AND newer.platform_id = event.platform_id
                    AND newer.source_context = event.source_context
                    AND newer.target_provider = event.target_provider
                    AND newer.target_id = event.target_id
                    AND newer.id > event.id
              )
              AND NOT EXISTS (
                  SELECT 1 FROM {_LINKS} link
                  WHERE link.platform_id = event.platform_id
                    AND link.source_context = event.source_context
                    AND link.provider = event.target_provider
                    AND link.provider_id = event.target_id
              )
            """))  # nosec B608


def _refresh_candidate_projection() -> None:
    """Clear only regenerable candidate rows before adding their bounded target key."""
    op.execute(sa.text(f"DELETE FROM {_TOKENS}"))  # nosec B608
    op.execute(sa.text(f"DELETE FROM {_CANDIDATES}"))  # nosec B608
    _ensure_unique_index(_TARGET_CANDIDATE_KEY, _CANDIDATES, _TARGET_CANDIDATE_COLUMNS)


def upgrade() -> None:
    """Converge schema and derived projections after an interruptible MariaDB upgrade."""
    _replace_legacy_link_key()
    _refresh_candidate_projection()
    op.execute(  # nosec B608
        sa.text("UPDATE metadata_learning_model_states SET model_version = ''")
    )
    _refresh_link_projection()


def _multiple_links_per_context() -> bool:
    """Downgrade cannot represent simultaneous provider targets without data loss."""
    return bool(op.get_bind().execute(sa.text(f"""
                SELECT 1 FROM {_LINKS}
                GROUP BY platform_id, source_context
                HAVING COUNT(*) > 1
                LIMIT 1
                """)).first())  # nosec B608


def downgrade() -> None:
    """Refuse a narrowing downgrade that would delete provider-qualified links."""
    if _multiple_links_per_context():
        raise RuntimeError(
            "Cannot downgrade provider-qualified learning links without losing "
            "materialized evidence"
        )
    if _key_present(_TARGET_CANDIDATE_KEY, _CANDIDATES, _TARGET_CANDIDATE_COLUMNS):
        op.drop_index(_TARGET_CANDIDATE_KEY, table_name=_CANDIDATES)
    if _key_present(_TARGET_LINK_KEY, _LINKS, _TARGET_LINK_COLUMNS):
        op.drop_constraint(_TARGET_LINK_KEY, _LINKS, type_="unique")
    _ensure_unique_key(_LEGACY_LINK_KEY, _LINKS, _LEGACY_LINK_COLUMNS)
