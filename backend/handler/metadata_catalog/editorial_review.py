"""Conservative, individual editorial decisions for catalog contributions."""

import json

from handler.metadata_catalog.curation import _parse_evidence, is_portable_draft_field
from handler.metadata_catalog.package_schema import CatalogEntryInput, CatalogTextInput
from models.metadata_catalog import CatalogCurationDraft, CatalogCurationField


def validate_approval(
    draft: CatalogCurationDraft,
    field: CatalogCurationField,
    *,
    identifier_reviewed: bool = False
) -> None:
    """Check portability without promoting community evidence into local training."""
    if (
        not field.rights_confirmed
        or not field.provenance
        or not is_portable_draft_field(field)
    ):
        raise ValueError("contribution_rights_or_source_missing")
    if not field.value.strip():
        raise ValueError("contribution_value_missing")
    if field.field == "identifiers" and not identifier_reviewed:
        raise ValueError("identifier_individual_conflict_review_required")
    if field.field == "learning_evidence":
        evidence = _parse_evidence(field)
        if any(item.state != "active" for item in evidence):
            raise ValueError("evidence_conflict_or_withdrawal_review_required")
    elif field.field == "description":
        try:
            CatalogTextInput(
                locale=field.locale, value=field.value, provenance=field.provenance
            )
        except ValueError as error:
            raise ValueError("invalid_contribution_description") from error
    elif field.field == "aliases":
        try:
            CatalogEntryInput.model_validate(
                {
                    "catalog_id": draft.catalog_id,
                    "revision": 0,
                    "kind": "game",
                    "title": "validation",
                    "aliases": json.loads(field.value),
                }
            )
        except ValueError as error:
            raise ValueError("invalid_contribution_aliases") from error
    elif field.field == "title" and len(field.value) > 700:
        raise ValueError("invalid_contribution_title")
    elif field.field == "kind" and len(field.value) > 32:
        raise ValueError("invalid_contribution_kind")
    elif field.field == "platform_key" and len(field.value) > 120:
        raise ValueError("invalid_contribution_platform")
