"""Check combined per-identity package limits across selection pages."""

from collections import defaultdict

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.metadata_catalog.curation import (
    _parse_evidence,
    _parse_json_field,
    is_exportable_draft_field,
)
from handler.metadata_catalog.package import CatalogIdentifierInput
from handler.metadata_catalog.publication_candidate_extras import _evidence_independence
from handler.metadata_catalog.publication_provenance import public_provenance
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityIdentityLink,
    CatalogCurationField,
    CatalogIdentifier,
    CatalogLocalizedText,
)
from models.metadata_catalog_selection import CatalogEditorialSelectionItem

MAX_FIELDS_PER_IDENTITY = 200


def combined_selection_unknown(
    session: Session,
    selection_id: str,
    generation_id: int,
    namespace: str,
    rows: list,
    entries: dict,
    complete_new: set,
) -> set[int]:
    """Stream selected fields and use a fixed number of queries per preview page."""
    del namespace, complete_new
    draft_catalog = {draft.id: draft.catalog_id for _, draft in rows}
    draft_ids = set(draft_catalog)
    base_query = (
        select(CatalogCurationField.draft_id, func.count())
        .join(
            CatalogEditorialSelectionItem,
            CatalogEditorialSelectionItem.source_id == CatalogCurationField.id,
        )
        .where(
            CatalogEditorialSelectionItem.selection_id == selection_id,
            CatalogEditorialSelectionItem.excluded.is_(False),
            CatalogCurationField.draft_id.in_(draft_ids),
            CatalogCurationField.review_status == "approved",
            CatalogCurationField.rights_confirmed.is_(True),
        )
        .group_by(CatalogCurationField.draft_id)
    )
    counts = dict(session.execute(base_query).all())
    oversized = {
        key for key, value in counts.items() if value > MAX_FIELDS_PER_IDENTITY
    }
    unknown = {field.id for field, draft in rows if draft.id in oversized}
    eligible = draft_ids - oversized
    if not eligible:
        return unknown
    entry_ids = [entry.id for entry in entries.values()]
    identifier_counts = dict(
        session.execute(
            select(CatalogIdentifier.entry_id, func.count())
            .where(CatalogIdentifier.entry_id.in_(entry_ids))
            .group_by(CatalogIdentifier.entry_id)
        ).all()
    )
    text_counts = dict(
        session.execute(
            select(CatalogLocalizedText.entry_id, func.count())
            .where(CatalogLocalizedText.entry_id.in_(entry_ids))
            .group_by(CatalogLocalizedText.entry_id)
        ).all()
    )
    existing_descriptions = set(
        session.execute(
            select(CatalogLocalizedText.entry_id, CatalogLocalizedText.locale).where(
                CatalogLocalizedText.entry_id.in_(entry_ids),
                CatalogLocalizedText.field == "description",
            )
        ).all()
    )
    evidence_counts = dict(
        session.execute(
            select(CatalogCommunityIdentityLink.catalog_id, func.count())
            .join(
                CatalogCommunityEvidence,
                CatalogCommunityEvidence.identity_link_id
                == CatalogCommunityIdentityLink.id,
            )
            .where(
                CatalogCommunityEvidence.generation_id == generation_id,
                CatalogCommunityIdentityLink.generation_id == generation_id,
                CatalogCommunityIdentityLink.catalog_id.in_(
                    list(draft_catalog.values())
                ),
            )
            .group_by(CatalogCommunityIdentityLink.catalog_id)
        ).all()
    )
    selected = (
        select(
            CatalogCurationField.id,
            CatalogCurationField.draft_id,
            CatalogCurationField.field,
            CatalogCurationField.locale,
            case(
                (
                    CatalogCurationField.field.in_(
                        ("identifiers", "learning_evidence")
                    ),
                    CatalogCurationField.value,
                ),
                else_=None,
            ),
            CatalogCurationField.provenance,
            CatalogCurationField.public_context_confirmed,
            CatalogCurationField.revision,
            CatalogEditorialSelectionItem.expected_revision,
        )
        .join(
            CatalogEditorialSelectionItem,
            CatalogEditorialSelectionItem.source_id == CatalogCurationField.id,
        )
        .where(
            CatalogEditorialSelectionItem.selection_id == selection_id,
            CatalogEditorialSelectionItem.excluded.is_(False),
            CatalogCurationField.draft_id.in_(eligible),
            CatalogCurationField.review_status == "approved",
            CatalogCurationField.rights_confirmed.is_(True),
        )
        .execution_options(yield_per=100)
    )
    groups: dict[str, dict] = {}
    for (
        field_id,
        draft_id,
        field_name,
        locale,
        value,
        provenance,
        public,
        revision,
        expected,
    ) in session.execute(selected):
        field = CatalogCurationField(
            field=field_name,
            value=value,
            rights_confirmed=True,
            public_context_confirmed=public,
            review_status="approved",
        )
        if (
            revision != expected
            or not is_exportable_draft_field(field)
            or not public_provenance(provenance)
        ):
            continue
        catalog = draft_catalog[draft_id]
        group = groups.setdefault(
            catalog, {"keys": defaultdict(list), "additions": defaultdict(list)}
        )
        try:
            if field_name == "identifiers":
                item = _parse_json_field(field, CatalogIdentifierInput)
                if len(item) != 1:
                    continue
                item = item[0]
                key = (
                    field_name,
                    canonical_provider(item.namespace),
                    item.value,
                    item.platform_key,
                    item.context,
                )
                group["keys"][key].append(field_id)
                group["additions"][field_name].append(field_id)
            elif field_name == "learning_evidence":
                item = _parse_evidence(field)
                if len(item) != 1:
                    continue
                group["keys"][(field_name, _evidence_independence(item[0]))].append(
                    field_id
                )
                group["additions"][field_name].append(field_id)
            elif field_name == "description":
                normalized = normalize_locale(locale)
                group["keys"][(field_name, normalized)].append(field_id)
                entry = entries.get(catalog)
                if entry is None or (entry.id, normalized) not in existing_descriptions:
                    group["additions"][field_name].append(field_id)
            elif field_name in {"title", "kind", "platform_key", "aliases"}:
                group["keys"][(field_name,)].append(field_id)
        except (ValueError, TypeError, IndexError):
            unknown.add(field_id)
    for catalog, group in groups.items():
        for ids in group["keys"].values():
            if len(ids) > 1:
                unknown.update(ids)
        entry = entries.get(catalog)
        for field_name, used, maximum in (
            ("identifiers", identifier_counts.get(entry.id, 0) if entry else 0, 64),
            ("learning_evidence", evidence_counts.get(catalog, 0), 64),
            ("description", text_counts.get(entry.id, 0) if entry else 0, 32),
        ):
            ids = group["additions"][field_name]
            if used + len(ids) > maximum:
                unknown.update(ids)
    return unknown
