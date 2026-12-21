"""Private curation projection with an explicit rights gate for every field."""

from __future__ import annotations

from handler.metadata_catalog.package import CatalogEntryInput, CatalogTextInput
from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField


class CatalogRightsError(ValueError):
    """A curation draft contains a field without release permission."""


def draft_to_export_entry(
    draft: CatalogCurationDraft, fields: list[CatalogCurationField]
) -> CatalogEntryInput:
    """Project only reviewed draft fields into the catalog's positive DTO."""
    if not fields or any(not field.rights_confirmed for field in fields):
        raise CatalogRightsError("every exported draft field needs confirmed rights")
    texts: dict[str, list[CatalogTextInput]] = {}
    scalar_fields: dict[str, str] = {}
    for field in fields:
        if field.locale:
            texts.setdefault(field.field, []).append(
                CatalogTextInput(
                    locale=field.locale,
                    value=field.value,
                    provenance=field.provenance,
                )
            )
        else:
            scalar_fields[field.field] = field.value
    title = scalar_fields.pop("title", None)
    if not title:
        raise CatalogRightsError("a reviewed title is required for export")
    return CatalogEntryInput(
        catalog_id=draft.catalog_id,
        revision=0,
        kind=scalar_fields.pop("kind", "game"),
        title=title,
        fields=scalar_fields,
        texts=texts,
    )
