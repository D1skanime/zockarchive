"""Record explicit description disputes against a known catalog generation."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.database.metadata_catalog_identity_conflicts import _active_generation
from handler.metadata.manual_description import normalize_locale
from models.metadata_catalog import (
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogEntryState,
    CatalogLocalizedText,
)
from models.metadata_catalog_editorial import CatalogContributionConflict


def record_contribution_conflict(
    session: Session,
    draft: CatalogCurationDraft,
    field: CatalogCurationField,
    reason: str,
) -> None:
    """Require a differing real base value and an explicit editorial reason."""
    if field.field != "description":
        raise ValueError("description_conflict_required")
    try:
        locale = normalize_locale(field.locale)
    except ValueError as error:
        raise ValueError("invalid_contribution_description") from error
    generation = _active_generation(session, draft.namespace, lock=True)
    if generation is None:
        raise ValueError("catalog_comparison_unavailable")
    current = session.scalar(
        select(CatalogLocalizedText.value)
        .join(CatalogEntry, CatalogEntry.id == CatalogLocalizedText.entry_id)
        .where(
            CatalogEntry.generation_id == generation.id,
            CatalogEntry.catalog_id == draft.catalog_id,
            CatalogEntry.state == CatalogEntryState.ACTIVE,
            CatalogLocalizedText.field == "description",
            CatalogLocalizedText.locale == locale,
        )
    )
    if current is None or current == field.value:
        raise ValueError("catalog_comparison_unavailable_or_equal")
    conflict = session.get(CatalogContributionConflict, field.id)
    if conflict is None:
        conflict = CatalogContributionConflict(field_id=field.id)
        session.add(conflict)
    conflict.base_generation_id = generation.id
    conflict.active = True
    conflict.reason = reason
    conflict.detected_at = datetime.now(UTC)


def resolve_contribution_conflict(session: Session, field_id: int) -> None:
    conflict = session.get(CatalogContributionConflict, field_id)
    if conflict is None or not conflict.active:
        raise ValueError("contribution_conflict_not_found")
    conflict.active = False
