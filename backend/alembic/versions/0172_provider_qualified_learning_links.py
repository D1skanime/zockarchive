"""Allow simultaneous provider-qualified metadata-learning links.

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


def _active_confirmation_predicate(alias: str) -> str:
    """Return portable SQL for confirmations without a recorded withdrawal."""
    return (
        f"{alias}.kind = 'confirm' AND {alias}.is_active IS TRUE "  # nosec B608
        f"AND {alias}.target_provider IS NOT NULL AND {alias}.target_id IS NOT NULL "
        f"AND NOT EXISTS (SELECT 1 FROM {_EVENTS} withdrawn "
        f"WHERE withdrawn.kind = 'retract' "
        f"AND withdrawn.retracted_event_id = {alias}.id)"
    )


def upgrade() -> None:
    """Rebuild derived links from active, non-retracted provider targets."""
    op.drop_constraint("uq_metadata_learning_link_context", _LINKS, type_="unique")
    op.create_unique_constraint(
        "uq_metadata_learning_link_target",
        _LINKS,
        ["platform_id", "source_context", "provider", "provider_id"],
    )
    # Candidate rows are derived and must use the same semantic independence
    # key as links. Clearing them is safe: the next repository rebuild derives
    # them from the retained event ledger rather than from stale projections.
    op.execute(sa.text(f"DELETE FROM {_TOKENS}"))  # nosec B608
    op.execute(sa.text(f"DELETE FROM {_CANDIDATES}"))  # nosec B608
    op.create_index(
        "uq_metadata_learning_candidate_target",
        _CANDIDATES,
        ["platform_id", "source_context", "provider", "provider_id"],
        unique=True,
    )
    op.execute(  # nosec B608
        sa.text("UPDATE metadata_learning_model_states SET model_version = ''")
    )
    op.execute(sa.text(f"DELETE FROM {_LINKS}"))  # nosec B608
    active = _active_confirmation_predicate("event")
    newer = _active_confirmation_predicate("newer")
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
            """))  # nosec B608


def downgrade() -> None:
    """Keep one deterministic legacy link per context before narrowing."""
    op.execute(
        sa.text(
            f"DELETE FROM {_LINKS} WHERE id NOT IN "  # nosec B608
            f"(SELECT retained.id FROM (SELECT MAX(id) AS id FROM {_LINKS} "
            "GROUP BY platform_id, source_context) retained)"
        )
    )
    op.drop_index("uq_metadata_learning_candidate_target", table_name=_CANDIDATES)
    op.drop_constraint("uq_metadata_learning_link_target", _LINKS, type_="unique")
    op.create_unique_constraint(
        "uq_metadata_learning_link_context", _LINKS, ["platform_id", "source_context"]
    )
