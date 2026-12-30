"""Bounded reconstruction of already imported catalog entries for delta overlays."""

from collections import defaultdict
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata_catalog.package import CatalogEntryInput
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityIdentityLink,
    CatalogEntry,
    CatalogEntryState,
    CatalogIdentifier,
    CatalogLocalizedText,
    CatalogRelationship,
)


def project_entries(
    session: Session, entries: Sequence[CatalogEntry]
) -> dict[int, CatalogEntryInput]:
    """Fetch child records once per bounded page, never once per base entry."""
    if not entries:
        return {}
    entry_ids = [entry.id for entry in entries]
    catalog_ids = [entry.catalog_id for entry in entries]
    generation_id = entries[0].generation_id
    if any(entry.generation_id != generation_id for entry in entries):
        raise ValueError("entry projection requires one generation")
    texts: defaultdict[int, defaultdict[str, list[dict[str, object]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    identifiers = defaultdict(list)
    relationships = defaultdict(list)
    evidence_by_catalog = defaultdict(list)
    for text in session.scalars(
        select(CatalogLocalizedText).where(CatalogLocalizedText.entry_id.in_(entry_ids))
    ):
        texts[text.entry_id][text.field].append(
            {"locale": text.locale, "value": text.value, "provenance": text.provenance}
        )
    for item in session.scalars(
        select(CatalogIdentifier).where(CatalogIdentifier.entry_id.in_(entry_ids))
    ):
        identifiers[item.entry_id].append(
            {
                "namespace": item.namespace,
                "value": item.value,
                "platform_key": item.platform_key,
                "context": item.context,
            }
        )
    for item in session.scalars(
        select(CatalogRelationship).where(CatalogRelationship.entry_id.in_(entry_ids))
    ):
        relationships[item.entry_id].append(
            {"catalog_id": item.target_catalog_id, "relation": item.relation}
        )
    evidence_rows = session.execute(
        select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityEvidence.identity_link_id
            == CatalogCommunityIdentityLink.id,
        )
        .where(
            CatalogCommunityIdentityLink.generation_id == generation_id,
            CatalogCommunityIdentityLink.catalog_id.in_(catalog_ids),
            CatalogCommunityEvidence.generation_id == generation_id,
        )
    )
    for evidence, link in evidence_rows:
        evidence_by_catalog[link.catalog_id].append(
            {
                "identity": {
                    "namespace": link.identity_namespace,
                    "value": link.identity_value,
                    "platform_key": link.platform_key,
                },
                "provider": {
                    "namespace": evidence.provider_namespace,
                    "value": evidence.provider_id,
                },
                "original_context": evidence.original_context,
                "aliases": evidence.aliases,
                "provenance": evidence.provenance,
                "revision": evidence.revision,
                "valid_from": evidence.valid_from,
                "valid_until": evidence.valid_until,
                "state": evidence.state.value,
                "retracted_evidence_key": evidence.retracted_evidence_key,
                "conflict_reason": evidence.conflict_reason,
            }
        )
    return {
        entry.id: CatalogEntryInput(
            catalog_id=entry.catalog_id,
            revision=entry.revision,
            kind=entry.kind,
            title=entry.title,
            platform_key=entry.platform_key,
            aliases=entry.aliases,
            identifiers=identifiers[entry.id],
            texts=dict(texts[entry.id]),
            relationships=relationships[entry.id],
            fields=entry.fields,
            learning_evidence=evidence_by_catalog[entry.catalog_id],
            tombstone=entry.state is CatalogEntryState.TOMBSTONED,
        )
        for entry in entries
    }
