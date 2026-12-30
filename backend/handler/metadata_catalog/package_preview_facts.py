"""Bounded factual classification for a contribution selection preview.

This does not create, authorize, sign, or publish a package.
"""

import json

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.curation import is_exportable_draft_field
from handler.metadata_catalog.publication_provenance import public_provenance
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityIdentityLink,
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogLocalizedText,
    CatalogRelease,
    CatalogTrustLevel,
)


def classify_package_fields(
    session: Session, generation_id: int, items: list, selection_id: str | None = None
) -> dict[int, str]:
    """Classify only comparable approved fields, without revealing raw contexts."""
    outcomes: dict[int, str] = {}
    ids = [item.source_id for item in items if not item.excluded]
    if not ids:
        return outcomes
    rows = session.execute(
        select(CatalogCurationField, CatalogCurationDraft)
        .join(
            CatalogCurationDraft,
            CatalogCurationDraft.id == CatalogCurationField.draft_id,
        )
        .where(CatalogCurationField.id.in_(ids))
    ).all()
    if len(rows) != len(ids):
        raise ValueError("selection_membership_changed")
    catalog_ids = {draft.catalog_id for _, draft in rows}
    entries = {
        entry.catalog_id: entry
        for entry in session.scalars(
            select(CatalogEntry).where(
                CatalogEntry.generation_id == generation_id,
                CatalogEntry.state == CatalogEntryState.ACTIVE,
                CatalogEntry.catalog_id.in_(catalog_ids),
            )
        )
    }
    tombstoned_catalogs = set(
        session.scalars(
            select(CatalogEntry.catalog_id).where(
                CatalogEntry.generation_id == generation_id,
                CatalogEntry.state == CatalogEntryState.TOMBSTONED,
                CatalogEntry.catalog_id.in_(catalog_ids),
            )
        )
    )
    new_catalogs = catalog_ids - set(entries) - tombstoned_catalogs
    complete_new = set()
    if new_catalogs and selection_id:
        from models.metadata_catalog_selection import CatalogEditorialSelectionItem

        prerequisites = session.execute(
            select(
                CatalogCurationDraft.catalog_id,
                CatalogCurationField,
                CatalogEditorialSelectionItem,
            )
            .join(
                CatalogCurationField,
                CatalogCurationField.draft_id == CatalogCurationDraft.id,
            )
            .join(
                CatalogEditorialSelectionItem,
                CatalogEditorialSelectionItem.source_id == CatalogCurationField.id,
            )
            .where(
                CatalogCurationDraft.catalog_id.in_(new_catalogs),
                CatalogEditorialSelectionItem.selection_id == selection_id,
                CatalogEditorialSelectionItem.excluded.is_(False),
                CatalogCurationField.field.in_(("title", "kind")),
            )
        ).all()
        names: dict[str, set[str]] = {}
        for catalog_id, field, member in prerequisites:
            if (
                field.review_status == "approved"
                and is_exportable_draft_field(field)
                and public_provenance(field.provenance)
                and field.revision == member.expected_revision
            ):
                names.setdefault(catalog_id, set()).add(field.field)
        complete_new = {
            catalog_id
            for catalog_id, fields in names.items()
            if {"title", "kind"}.issubset(fields)
        }
    trust = session.scalar(
        select(CatalogRelease.trust_level)
        .join(CatalogGeneration, CatalogGeneration.release_id == CatalogRelease.id)
        .where(CatalogGeneration.id == generation_id)
    )
    if trust is None:
        raise ValueError("catalog_generation_not_found")
    private_evidence_catalogs = set()
    if trust != CatalogTrustLevel.OFFICIAL:
        private_evidence_catalogs = set(
            session.scalars(
                select(CatalogCommunityIdentityLink.catalog_id)
                .join(
                    CatalogCommunityEvidence,
                    CatalogCommunityEvidence.identity_link_id
                    == CatalogCommunityIdentityLink.id,
                )
                .where(
                    CatalogCommunityIdentityLink.generation_id == generation_id,
                    CatalogCommunityEvidence.generation_id == generation_id,
                    CatalogCommunityIdentityLink.catalog_id.in_(catalog_ids),
                )
                .distinct()
            )
        )
    from handler.metadata_catalog.publication_base_evidence_guard import (
        unsafe_base_evidence_catalogs,
    )

    release = session.get(
        CatalogRelease, session.get(CatalogGeneration, generation_id).release_id
    )
    if release is None:
        raise ValueError("catalog_generation_not_found")
    unsafe_evidence_catalogs = unsafe_base_evidence_catalogs(
        session, release.namespace, generation_id, set(entries)
    )
    text_keys = []
    for field, draft in rows:
        if field.field == "description" and draft.catalog_id in entries:
            try:
                text_keys.append(
                    (entries[draft.catalog_id].id, normalize_locale(field.locale))
                )
            except ValueError:
                pass
    descriptions = {}
    if text_keys:
        descriptions = {
            (row.entry_id, row.locale): row.value
            for row in session.scalars(
                select(CatalogLocalizedText).where(
                    CatalogLocalizedText.field == "description",
                    tuple_(
                        CatalogLocalizedText.entry_id, CatalogLocalizedText.locale
                    ).in_(text_keys),
                )
            )
        }
    from handler.metadata_catalog.publication_candidate_extras import (
        extra_candidate_outcomes,
    )

    reviewed_rows = [
        (field, draft)
        for field, draft in rows
        if field.review_status == "approved"
        and is_exportable_draft_field(field)
        and public_provenance(field.provenance)
    ]
    extras = extra_candidate_outcomes(
        session, release.namespace, generation_id, reviewed_rows, entries, complete_new
    )
    for field, draft in rows:
        if field.review_status != "approved" or not is_exportable_draft_field(field):
            outcomes[field.id] = "excluded"
            continue
        if not public_provenance(field.provenance):
            outcomes[field.id] = "unknown"
            continue
        # Revived catalog identities and locally imported evidence require separate review.
        if (
            draft.catalog_id in tombstoned_catalogs
            or draft.catalog_id in private_evidence_catalogs
            or draft.catalog_id in unsafe_evidence_catalogs
        ):
            outcomes[field.id] = "unknown"
            continue
        if field.field in {"identifiers", "learning_evidence"}:
            outcomes[field.id] = extras.get(field.id, "unknown")
            continue
        entry = entries.get(draft.catalog_id)
        if entry is None:
            if draft.catalog_id in complete_new and field.field in {
                "title",
                "kind",
                "platform_key",
                "aliases",
                "description",
            }:
                outcomes[field.id] = "added"
            else:
                outcomes[field.id] = "unknown"
            continue
        try:
            if field.field == "description":
                current = descriptions.get((entry.id, normalize_locale(field.locale)))
                proposed = field.value
            elif field.field in {"title", "kind", "platform_key"}:
                current = getattr(entry, field.field)
                proposed = field.value
            elif field.field == "aliases":
                current = entry.aliases
                proposed = json.loads(field.value)
                if not isinstance(proposed, list):
                    raise ValueError("invalid aliases")
            else:
                outcomes[field.id] = "unknown"
                continue
        except (ValueError, TypeError):
            outcomes[field.id] = "unknown"
            continue
        if current is None:
            outcomes[field.id] = "added"
        elif current == proposed:
            outcomes[field.id] = "unchanged"
        else:
            outcomes[field.id] = "changed"
    if selection_id:
        from handler.metadata_catalog.publication_selection_guard import (
            combined_selection_unknown,
        )

        for field_id in combined_selection_unknown(
            session,
            selection_id,
            generation_id,
            release.namespace,
            rows,
            entries,
            complete_new,
        ):
            if field_id in outcomes:
                outcomes[field_id] = "unknown"
    return outcomes


def package_preview_facts(
    session: Session, generation_id: int, items: list, selection_id: str | None = None
) -> dict[str, int]:
    totals = {"added": 0, "changed": 0, "unchanged": 0, "excluded": 0, "unknown": 0}
    for outcome in classify_package_fields(
        session, generation_id, items, selection_id
    ).values():
        totals[outcome] += 1
    return totals
