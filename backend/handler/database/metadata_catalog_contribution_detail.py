"""Individual, bounded comparisons between private drafts and active catalog data."""

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from decorators.database import begin_session
from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.package import is_private_filesystem_path
from models.metadata_catalog import (
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogLocalizedText,
    CatalogRelease,
)

_DISPLAYABLE = frozenset({"title", "kind", "platform_key", "description", "aliases"})


class MetadataCatalogContributionDetail:
    """Keep field comparisons separate from private evidence and source contexts."""

    @begin_session
    def get_catalog_contribution_detail(
        self, field_id: int, *, session: Session = None
    ) -> dict:  # type: ignore
        row = session.execute(
            select(CatalogCurationField, CatalogCurationDraft)
            .join(
                CatalogCurationDraft,
                CatalogCurationDraft.id == CatalogCurationField.draft_id,
            )
            .where(CatalogCurationField.id == field_id)
        ).one_or_none()
        if row is None:
            raise LookupError("contribution_not_found")
        field, draft = row
        catalog_row = session.execute(
            select(CatalogEntry, CatalogGeneration)
            .select_from(CatalogGeneration)
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .outerjoin(
                CatalogEntry,
                (CatalogEntry.generation_id == CatalogGeneration.id)
                & (CatalogEntry.catalog_id == draft.catalog_id)
                & (CatalogEntry.state == CatalogEntryState.ACTIVE),
            )
            .where(
                CatalogRelease.namespace == draft.namespace,
                CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            )
        ).one_or_none()
        current = None
        generation_id = None
        if catalog_row is not None:
            entry, generation = catalog_row
            generation_id = generation.id
            if entry is None:
                pass
            elif field.field in {"title", "kind", "platform_key"}:
                current = getattr(entry, field.field)
            elif field.field == "aliases":
                current = json.dumps(entry.aliases, ensure_ascii=False)
            elif field.field == "description":
                try:
                    locale = normalize_locale(field.locale)
                except ValueError:
                    locale = field.locale
                current = session.scalar(
                    select(CatalogLocalizedText.value).where(
                        CatalogLocalizedText.entry_id == entry.id,
                        CatalogLocalizedText.field == "description",
                        CatalogLocalizedText.locale == locale,
                    )
                )
        provenance = {
            key: value
            for key, value in field.provenance.items()
            if isinstance(key, str)
            and isinstance(value, str)
            and not is_private_filesystem_path(key)
            and not is_private_filesystem_path(value)
        }
        return {
            "id": field.id,
            "draft_id": draft.id,
            "catalog_id": draft.catalog_id,
            "namespace": draft.namespace,
            "generation_id": generation_id,
            "field": field.field,
            "locale": field.locale,
            "revision": field.revision,
            "review_status": field.review_status,
            "rights_confirmed": field.rights_confirmed,
            "public_context_confirmed": field.public_context_confirmed,
            "provenance": provenance,
            "current_value": current,
            "proposed_value": field.value if field.field in _DISPLAYABLE else None,
            "comparison_available": field.field in _DISPLAYABLE and current is not None,
        }
