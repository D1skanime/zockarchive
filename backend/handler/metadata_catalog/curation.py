"""Private curation projection with an explicit rights gate for portable fields."""

from __future__ import annotations

import json
import re

from handler.metadata_catalog.package import (
    CatalogEntryInput,
    CatalogIdentifierInput,
    CatalogLearningEvidenceInput,
    CatalogTextInput,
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
_PRIVATE_PATH = re.compile(r"^(?:[A-Za-z]:[\\/]|/|\\\\)")


def is_portable_draft_field(field: CatalogCurationField) -> bool:
    """Return whether a reviewed draft field has an explicit package projection."""
    return field.field in _ENTRY_FIELD_NAMES


def _parse_json_field(
    field: CatalogCurationField, model: type[CatalogIdentifierInput]
) -> list[CatalogIdentifierInput]:
    try:
        return [model.model_validate_json(field.value)]
    except ValueError as error:
        raise CatalogRightsError(f"invalid reviewed {field.field} field") from error


def _parse_evidence(field: CatalogCurationField) -> list[CatalogLearningEvidenceInput]:
    try:
        evidence = CatalogLearningEvidenceInput.model_validate_json(field.value)
    except ValueError as error:
        raise CatalogRightsError("invalid reviewed learning evidence") from error
    if any(
        _PRIVATE_PATH.match(value)
        for value in evidence.original_context.model_dump().values()
        if isinstance(value, str)
    ):
        raise CatalogRightsError("learning evidence cannot contain a private path")
    return [evidence]


def draft_to_export_entry(
    draft: CatalogCurationDraft, fields: list[CatalogCurationField]
) -> CatalogEntryInput:
    """Project only reviewed draft fields into the catalog's positive DTO."""
    fields = [
        field
        for field in fields
        if field.rights_confirmed and is_portable_draft_field(field)
    ]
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
