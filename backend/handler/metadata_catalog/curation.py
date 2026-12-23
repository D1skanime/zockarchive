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
    fields = [field for field in fields if field.rights_confirmed]
    if not fields:
        raise CatalogRightsError("at least one reviewed field is required for export")
    texts: dict[str, list[CatalogTextInput]] = {}
    scalar_fields: dict[str, str] = {}
    titles: list[str] = []
    for field in fields:
        # The V1 entry title is its required display identity, not a localized
        # description. Accept legacy locale-tagged titles so saved private drafts
        # remain exportable while new writes use the canonical empty locale.
        if field.field == "title":
            titles.append(field.value)
            continue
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
    if not titles:
        raise CatalogRightsError("a reviewed title is required for export")
    unique_titles = set(titles)
    if len(unique_titles) != 1:
        raise CatalogRightsError("reviewed title values conflict")
    title = unique_titles.pop()
    return CatalogEntryInput(
        catalog_id=draft.catalog_id,
        revision=0,
        kind=scalar_fields.pop("kind", "game"),
        title=title,
        fields=scalar_fields,
        texts=texts,
    )
