"""Construct one explicit, reviewed evidence tombstone without changing local data."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata_catalog.importer import entry_input_from_database
from handler.metadata_catalog.package import stable_evidence_key
from handler.metadata_catalog.publication_entries import _reject_private_paths
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogEntry,
    CatalogEntryState,
)
from models.metadata_catalog_evidence_editorial import (
    CatalogEvidenceIndex,
    CatalogEvidenceReview,
)
from models.metadata_catalog_publication import CatalogPublication


def withdrawal_entry(session: Session, job: CatalogPublication):
    row = session.execute(
        select(CatalogCommunityEvidence, CatalogCommunityIdentityLink, CatalogEntry)
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityIdentityLink.id
            == CatalogCommunityEvidence.identity_link_id,
        )
        .join(
            CatalogEntry,
            (CatalogEntry.generation_id == CatalogCommunityEvidence.generation_id)
            & (CatalogEntry.catalog_id == CatalogCommunityIdentityLink.catalog_id),
        )
        .where(
            CatalogCommunityEvidence.id == job.evidence_id,
            CatalogCommunityEvidence.generation_id == job.generation_id,
            CatalogCommunityIdentityLink.generation_id == job.generation_id,
            CatalogEntry.state == CatalogEntryState.ACTIVE,
        )
    ).one_or_none()
    if row is None:
        raise ValueError("evidence_not_found")
    evidence, identity, entry = row
    review = session.get(CatalogEvidenceReview, evidence.id)
    if (
        evidence.state != CatalogCommunityEvidenceState.ACTIVE
        or evidence.revision != job.evidence_revision
        or evidence.evidence_key != job.evidence_key
        or review is None
        or review.status != "withdrawal_requested"
        or review.revision != job.evidence_review_revision
    ):
        raise ValueError("evidence_review_changed")
    from handler.metadata_catalog.publication_base_evidence_guard import (
        unsafe_base_evidence_catalogs,
    )

    if unsafe_base_evidence_catalogs(
        session, job.namespace, job.generation_id, {identity.catalog_id}
    ):
        raise ValueError("publication_base_withdrawal_unknown")
    value = entry_input_from_database(session, entry)
    items = []
    found = 0
    for item in value.learning_evidence:
        if stable_evidence_key(job.namespace, item) == evidence.evidence_key:
            items.append(
                item.model_copy(
                    update={
                        "state": "tombstoned",
                        "retracted_evidence_key": evidence.evidence_key,
                    }
                )
            )
            found += 1
        else:
            items.append(item)
    if found != 1:
        raise ValueError("evidence_identity_changed")
    value = value.model_copy(
        update={"learning_evidence": items, "revision": entry.revision + 1}
    )
    _reject_private_paths(value.model_dump(mode="json"))
    index = session.get(CatalogEvidenceIndex, evidence.id)
    change = {
        "field_id": evidence.id,
        "field_revision": evidence.revision,
        "catalog_id": identity.catalog_id,
        "field_name": "learning_evidence",
        "locale": index.language or "" if index else "",
        "platform": identity.platform_key,
        "outcome": "withdrawal",
        "old_value": None,
        "proposed_value": evidence.evidence_key,
    }
    return value, [change]
