"""Fetch individual identifier-review provenance for a bounded event page."""

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from models.metadata_catalog_identifier_review import (
    CatalogIdentifierContributionDecision,
)


def identifier_decisions_for_events(
    session: Session, events: list
) -> dict[tuple[int, int], dict]:
    keys = [
        (event.field_id, event.revision)
        for event in events
        if event.field_id is not None
    ]
    if not keys:
        return {}
    rows = session.scalars(
        select(CatalogIdentifierContributionDecision).where(
            tuple_(
                CatalogIdentifierContributionDecision.field_id,
                CatalogIdentifierContributionDecision.revision,
            ).in_(keys)
        )
    )
    return {
        (row.field_id, row.revision): {
            "generation_id": row.generation_id,
            "provider_group_id": row.provider_group_id,
            "provider_group_revision": row.provider_group_revision,
            "identity_group_id": row.identity_group_id,
            "identity_group_revision": row.identity_group_revision,
        }
        for row in rows
    }
