"""Page a revision-bound package candidate comparison without private contexts."""

import json

from sqlalchemy import select, tuple_

from handler.database.base_handler import sync_session
from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.editorial_namespace_revision import (
    lock_namespace_revision,
)
from handler.metadata_catalog.editorial_selection import owned_selection
from handler.metadata_catalog.editorial_selection_guard import (
    EditorialSelectionChanged,
    check_authority,
)
from handler.metadata_catalog.package_preview_facts import classify_package_fields
from models.metadata_catalog import (
    CatalogCurationDraft,
    CatalogCurationField,
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogLocalizedText,
    CatalogRelease,
)
from models.metadata_catalog_selection import CatalogEditorialSelectionItem


def package_preview_page(
    actor_id: int,
    credential_id: int | None,
    selection_id: str,
    revision: int,
    attempt: int,
    after: int,
    limit: int,
) -> dict:
    with sync_session.begin() as session:
        selection = owned_selection(session, selection_id, actor_id, credential_id)
        check_authority(session, selection, lock_generation=True)
        if (
            selection.target != "contribution"
            or selection.state != "ready"
            or selection.revision != revision
            or selection.preview_revision != revision
            or selection.preview_attempt != attempt
            or selection.preview_action != "package_preview"
            or selection.preview_counts is None
        ):
            raise EditorialSelectionChanged("publication_preview_changed")
        from handler.metadata_catalog.editorial_namespace_revision import (
            lock_global_projection_revision,
        )

        if (
            lock_global_projection_revision(session)
            != selection.package_global_revision
        ):
            raise EditorialSelectionChanged("selection_sources_changed")
        if (
            lock_namespace_revision(session, selection.namespace)
            != selection.package_namespace_revision
        ):
            raise EditorialSelectionChanged("selection_sources_changed")
        rows = session.execute(
            select(
                CatalogEditorialSelectionItem,
                CatalogCurationField,
                CatalogCurationDraft.catalog_id,
            )
            .join(
                CatalogCurationField,
                CatalogCurationField.id == CatalogEditorialSelectionItem.source_id,
            )
            .join(
                CatalogCurationDraft,
                CatalogCurationDraft.id == CatalogCurationField.draft_id,
            )
            .where(
                CatalogEditorialSelectionItem.selection_id == selection.id,
                CatalogEditorialSelectionItem.source_id > after,
            )
            .order_by(CatalogEditorialSelectionItem.source_id)
            .limit(limit + 1)
        ).all()
        more = len(rows) > limit
        rows = rows[:limit]
        if any(item.expected_revision != field.revision for item, field, _ in rows):
            raise EditorialSelectionChanged("selection_membership_changed")
        outcomes = classify_package_fields(
            session,
            selection.generation_id,
            [item for item, _, _ in rows],
            selection.id,
        )
        ids = [catalog_id for _, _, catalog_id in rows]
        entries = (
            {
                entry.catalog_id: entry
                for entry in session.scalars(
                    select(CatalogEntry).where(
                        CatalogEntry.generation_id == selection.generation_id,
                        CatalogEntry.state == CatalogEntryState.ACTIVE,
                        CatalogEntry.catalog_id.in_(ids),
                    )
                )
            }
            if ids
            else {}
        )
        target_platforms = {}
        if ids:
            platform_rows = session.execute(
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
                    CatalogCurationDraft.catalog_id.in_(ids),
                    CatalogEditorialSelectionItem.selection_id == selection.id,
                    CatalogEditorialSelectionItem.excluded.is_(False),
                    CatalogCurationField.field == "platform_key",
                    CatalogCurationField.review_status == "approved",
                    CatalogCurationField.rights_confirmed.is_(True),
                )
            ).all()
            from handler.metadata_catalog.publication_provenance import (
                public_provenance,
            )

            target_platforms = {
                catalog_id: field.value
                for catalog_id, field, member in platform_rows
                if field.revision == member.expected_revision
                and public_provenance(field.provenance)
            }
        text_keys = []
        for item, field, catalog_id in rows:
            if (
                not item.excluded
                and outcomes.get(field.id) in {"added", "changed"}
                and field.field == "description"
                and catalog_id in entries
            ):
                text_keys.append(
                    (entries[catalog_id].id, normalize_locale(field.locale))
                )
        descriptions = (
            {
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
            if text_keys
            else {}
        )
        result = []
        for item, field, catalog_id in rows:
            outcome = "excluded_by_selection" if item.excluded else outcomes[field.id]
            if outcome == "excluded":
                outcome = (
                    "conflict"
                    if field.review_status == "conflicted"
                    else "not_approved"
                )
            base = entries.get(catalog_id)
            old = proposed = valid_until = None
            if outcome in {"added", "changed"}:
                proposed = field.value
                if field.field == "learning_evidence":
                    from handler.metadata_catalog.curation import _parse_evidence

                    valid_until = _parse_evidence(field)[0].valid_until
                elif base is not None and field.field == "description":
                    old = descriptions.get((base.id, normalize_locale(field.locale)))
                elif base is not None and field.field == "aliases":
                    old = json.dumps(base.aliases, ensure_ascii=False)
                elif base is not None and field.field != "identifiers":
                    old = getattr(base, field.field)
            result.append(
                {
                    "field_id": field.id,
                    "field_revision": field.revision,
                    "catalog_id": catalog_id,
                    "field_name": field.field,
                    "locale": field.locale,
                    "platform": target_platforms.get(
                        catalog_id, base.platform_key if base else None
                    ),
                    "outcome": outcome,
                    "valid_until": valid_until,
                    "old_value": old,
                    "proposed_value": proposed,
                }
            )
        generation = session.get(CatalogGeneration, selection.generation_id)
        release = (
            session.get(CatalogRelease, generation.release_id) if generation else None
        )
        if generation is None or release is None:
            raise EditorialSelectionChanged("selection_generation_changed")
        return {
            "generation_id": generation.id,
            "base_manifest_digest": generation.manifest_digest,
            "base_trust": release.trust_level.value,
            "target_sequence": release.release_sequence + 1,
            "items": result,
            "next_after": rows[-1][0].source_id if more else None,
        }
