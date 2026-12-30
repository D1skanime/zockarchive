"""Private curation projection with an explicit rights gate for portable fields."""

from __future__ import annotations

import json

from handler.metadata_catalog.package import (
    CatalogEntryInput,
    CatalogIdentifierInput,
    CatalogLearningEvidenceInput,
    CatalogTextInput,
    is_private_filesystem_path,
)
from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField


class CatalogRightsError(ValueError):
    """A curation draft contains a field without release permission."""


_ENTRY_FIELD_NAMES = frozenset(
    {
        "aliases",
        "description",
        "identifiers",
        "kind",
        "learning_evidence",
        "platform_key",
        "title",
    }
)


def is_portable_draft_field(field: CatalogCurationField) -> bool:
    """Return whether a reviewed draft field has an explicit package projection."""
    return field.field in _ENTRY_FIELD_NAMES


def is_exportable_draft_field(field: CatalogCurationField) -> bool:
    """A portable local field needs rights; evidence also needs review and public context."""
    if not field.rights_confirmed or not is_portable_draft_field(field):
        return False
    return field.field != "learning_evidence" or (
        field.review_status == "approved" and field.public_context_confirmed
    )


def _parse_json_field(
    field: CatalogCurationField, model: type[CatalogIdentifierInput]
) -> list[CatalogIdentifierInput]:
    """Accept one reviewed object or the proposal endpoint's bounded array."""
    try:
        raw_value = json.loads(field.value)
        values = raw_value if isinstance(raw_value, list) else [raw_value]
        return [model.model_validate(value) for value in values]
    except ValueError as error:
        raise CatalogRightsError(f"invalid reviewed {field.field} field") from error


def _parse_evidence(field: CatalogCurationField) -> list[CatalogLearningEvidenceInput]:
    """Validate every explicitly reviewed evidence proposal independently."""
    try:
        raw_value = json.loads(field.value)
        values = raw_value if isinstance(raw_value, list) else [raw_value]
        evidence_items = [
            CatalogLearningEvidenceInput.model_validate(value) for value in values
        ]
    except ValueError as error:
        raise CatalogRightsError("invalid reviewed learning evidence") from error
    if any(
        is_private_filesystem_path(value)
        for evidence in evidence_items
        for value in evidence.original_context.model_dump().values()
        if isinstance(value, str)
    ):
        raise CatalogRightsError("learning evidence cannot contain a private path")
    return evidence_items


def draft_to_export_entry(
    draft: CatalogCurationDraft, fields: list[CatalogCurationField]
) -> CatalogEntryInput:
    """Project only reviewed draft fields into the catalog's positive DTO."""
    fields = [field for field in fields if is_exportable_draft_field(field)]
    if not fields:
        raise CatalogRightsError("at least one reviewed field is required for export")
    texts: dict[str, list[CatalogTextInput]] = {}
    scalar_fields: dict[str, str] = {}
    titles: list[str] = []
    aliases: list[str] = []
    identifiers: list[CatalogIdentifierInput] = []
    learning_evidence: list[CatalogLearningEvidenceInput] = []
    for field in fields:
        # The V1 entry title is its required display identity, not a localized
        # description. Accept legacy locale-tagged titles so saved private drafts
        # remain exportable while new writes use the canonical empty locale.
        if field.field == "title":
            titles.append(field.value)
            continue
        if field.field == "aliases":
            try:
                parsed_aliases = CatalogEntryInput.model_validate(
                    {
                        "catalog_id": draft.catalog_id,
                        "revision": 0,
                        "kind": "game",
                        "title": "draft",
                        "aliases": json.loads(field.value),
                    }
                ).aliases
            except ValueError as error:
                raise CatalogRightsError("invalid reviewed aliases") from error
            aliases.extend(parsed_aliases)
            continue
        if field.field == "identifiers":
            identifiers.extend(_parse_json_field(field, CatalogIdentifierInput))
            continue
        if field.field == "learning_evidence":
            learning_evidence.extend(_parse_evidence(field))
            continue
        if field.locale:
            texts.setdefault(field.field, []).append(
                CatalogTextInput(
                    locale=field.locale,
                    value=field.value,
                    provenance=field.provenance,
                )
            )
        elif field.field in {"kind", "platform_key"}:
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
        platform_key=scalar_fields.pop("platform_key", None),
        aliases=list(dict.fromkeys(aliases)),
        identifiers=identifiers,
        fields=scalar_fields,
        texts=texts,
        learning_evidence=learning_evidence,
    )
