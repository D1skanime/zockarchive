"""Build checked delta entries in bounded, identity-ordered batches."""

import json
from collections.abc import Iterator

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.metadata_catalog.curation import (
    _parse_evidence,
    _parse_json_field,
    is_exportable_draft_field,
)
from handler.metadata_catalog.import_projection import project_entries
from handler.metadata_catalog.package import (
    CatalogEntryInput,
    CatalogIdentifierInput,
    CatalogTextInput,
    is_private_filesystem_path,
    stable_evidence_key,
)
from handler.metadata_catalog.package_preview_facts import classify_package_fields
from handler.metadata_catalog.publication_candidate_extras import _evidence_independence
from models.metadata_catalog import (
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogEntryState,
)
from models.metadata_catalog_selection import (
    CatalogEditorialSelection,
    CatalogEditorialSelectionItem,
)

FIELD_PAGE = 100
GROUP_BATCH = 5
MAX_FIELDS_PER_IDENTITY = 200


def _groups(
    session: Session, selection: CatalogEditorialSelection
) -> Iterator[list[tuple[CatalogCurationField, CatalogEditorialSelectionItem, str]]]:
    """Page materialized selection membership without loading it into the browser."""
    after_catalog = ""
    after_id = 0
    current_catalog = None
    current = []
    skipped = []
    while True:
        rows = session.execute(
            select(
                CatalogCurationField,
                CatalogEditorialSelectionItem,
                CatalogCurationDraft.catalog_id,
            )
            .join(
                CatalogEditorialSelectionItem,
                CatalogEditorialSelectionItem.source_id == CatalogCurationField.id,
            )
            .join(
                CatalogCurationDraft,
                CatalogCurationDraft.id == CatalogCurationField.draft_id,
            )
            .where(
                CatalogEditorialSelectionItem.selection_id == selection.id,
                CatalogCurationDraft.namespace == selection.namespace,
                or_(
                    CatalogCurationDraft.catalog_id > after_catalog,
                    and_(
                        CatalogCurationDraft.catalog_id == after_catalog,
                        CatalogCurationField.id > after_id,
                    ),
                ),
            )
            .order_by(CatalogCurationDraft.catalog_id, CatalogCurationField.id)
            .limit(FIELD_PAGE)
        ).all()
        if not rows:
            break
        for field, item, catalog_id in rows:
            if field.revision != item.expected_revision:
                raise ValueError("selection_membership_changed")
            if current_catalog is not None and current_catalog != catalog_id:
                if current:
                    yield current
                if skipped:
                    yield skipped
                current, skipped = [], []
            current_catalog = catalog_id
            if (
                item.excluded
                or field.review_status != "approved"
                or not is_exportable_draft_field(field)
            ):
                skipped.append((field, item, catalog_id))
                if len(skipped) >= FIELD_PAGE:
                    yield skipped
                    skipped = []
            else:
                current.append((field, item, catalog_id))
                if len(current) > MAX_FIELDS_PER_IDENTITY:
                    raise ValueError("publication_identity_too_many_fields")
        after_catalog, after_id = rows[-1][2], rows[-1][0].id
    if current:
        yield current
    if skipped:
        yield skipped


def _reject_private_paths(value) -> None:
    if isinstance(value, str) and is_private_filesystem_path(value):
        raise ValueError("publication_private_path")
    if isinstance(value, dict):
        for key, item in value.items():
            _reject_private_paths(key)
            _reject_private_paths(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _reject_private_paths(item)


def _batch(
    session: Session, selection: CatalogEditorialSelection, groups: list
) -> Iterator[tuple[CatalogEntryInput | None, list[dict]]]:
    rows = [row for group in groups for row in group]
    outcomes = classify_package_fields(
        session, selection.generation_id, [item for _, item, _ in rows], selection.id
    )
    ids = [group[0][2] for group in groups]
    base_entries = list(
        session.scalars(
            select(CatalogEntry).where(
                CatalogEntry.generation_id == selection.generation_id,
                CatalogEntry.state == CatalogEntryState.ACTIVE,
                CatalogEntry.catalog_id.in_(ids),
            )
        )
    )
    by_catalog = {entry.catalog_id: entry for entry in base_entries}
    projected = project_entries(session, base_entries)
    for group in groups:
        catalog_id = group[0][2]
        base = by_catalog.get(catalog_id)
        original = projected[base.id] if base is not None else None
        value = original.model_copy(deep=True) if original is not None else None
        if value is None:
            selected_values = {
                field.field: field.value
                for field, item, _ in group
                if not item.excluded
                and outcomes.get(field.id) == "added"
                and field.field in {"title", "kind"}
            }
            if {"title", "kind"}.issubset(selected_values):
                value = CatalogEntryInput(
                    catalog_id=catalog_id,
                    revision=1,
                    kind=selected_values["kind"],
                    title=selected_values["title"],
                )
        target_platform = next(
            (
                field.value
                for field, item, _ in group
                if not item.excluded
                and field.field == "platform_key"
                and outcomes.get(field.id) in {"added", "changed"}
            ),
            base.platform_key if base is not None else None,
        )
        changes = []
        changed = False
        for field, item, _ in group:
            outcome = "excluded_by_selection" if item.excluded else outcomes[field.id]
            if outcome == "unknown":
                raise ValueError("publication_requires_individual_review")
            if outcome == "excluded":
                outcome = (
                    "conflict"
                    if field.review_status == "conflicted"
                    else "not_approved"
                )
            before = after = valid_until = None
            if outcome in {"added", "changed"}:
                if value is None:
                    raise ValueError("publication_new_identity_requires_review")
                after = field.value
                if field.field == "description":
                    locale = normalize_locale(field.locale)
                    existing = value.texts.get("description", [])
                    before = next(
                        (text.value for text in existing if text.locale == locale), None
                    )
                    value.texts["description"] = [
                        text for text in existing if text.locale != locale
                    ] + [
                        CatalogTextInput(
                            locale=locale,
                            value=field.value,
                            provenance=field.provenance,
                        )
                    ]
                elif field.field in {"title", "kind", "platform_key"}:
                    before = getattr(value, field.field) if base is not None else None
                    setattr(value, field.field, field.value)
                elif field.field == "aliases":
                    before = json.dumps(value.aliases, ensure_ascii=False)
                    value.aliases = json.loads(field.value)
                elif field.field == "identifiers":
                    identifier = _parse_json_field(field, CatalogIdentifierInput)[0]
                    if any(
                        canonical_provider(existing.namespace)
                        == canonical_provider(identifier.namespace)
                        and existing.value == identifier.value
                        and existing.platform_key == identifier.platform_key
                        and existing.context == identifier.context
                        for existing in value.identifiers
                    ):
                        raise ValueError("publication_duplicate_identifier")
                    value.identifiers.append(identifier)
                elif field.field == "learning_evidence":
                    evidence = _parse_evidence(field)[0]
                    key = stable_evidence_key(selection.namespace, evidence)
                    independence = _evidence_independence(evidence)
                    if any(
                        stable_evidence_key(selection.namespace, existing) == key
                        or existing.retracted_evidence_key == key
                        or _evidence_independence(existing) == independence
                        for existing in value.learning_evidence
                    ):
                        raise ValueError("publication_duplicate_or_withdrawn_evidence")
                    value.learning_evidence.append(evidence)
                    valid_until = evidence.valid_until
                else:
                    raise ValueError("publication_field_requires_review")
                changed = True
            changes.append(
                {
                    "field_id": field.id,
                    "field_revision": field.revision,
                    "catalog_id": catalog_id,
                    "field_name": field.field,
                    "locale": field.locale,
                    "platform": target_platform,
                    "outcome": outcome,
                    "valid_until": valid_until,
                    "old_value": before,
                    "proposed_value": after,
                }
            )
        if changed:
            assert value is not None
            value.revision = base.revision + 1 if base is not None else 1
            _reject_private_paths(value.model_dump(mode="json"))
            value = CatalogEntryInput.model_validate(value.model_dump(mode="json"))
        else:
            value = None
        yield value, changes


def publication_entries(
    session: Session, selection: CatalogEditorialSelection
) -> Iterator[tuple[CatalogEntryInput | None, list[dict]]]:
    batch = []
    for group in _groups(session, selection):
        batch.append(group)
        if len(batch) >= GROUP_BATCH:
            yield from _batch(session, selection, batch)
            batch = []
    if batch:
        yield from _batch(session, selection, batch)
