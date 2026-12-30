"""Conservatively prevent publication of a known or unindexed withdrawal."""

from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from handler.metadata_catalog.community_retractions import (
    _is_semantic_retraction,
    community_evidence_independence_key_for,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogGeneration,
    CatalogRelease,
)
from models.metadata_catalog_evidence_editorial import (
    CatalogEvidenceIndex,
    CatalogEvidenceIndexBuild,
)


def unsafe_base_evidence_catalogs(
    session: Session, namespace: str, generation_id: int, catalog_ids: set[str]
) -> set[str]:
    """An unindexed or potentially retracted upstream observation is not republished."""
    if not catalog_ids:
        return set()
    rows = session.execute(
        select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityIdentityLink.id
            == CatalogCommunityEvidence.identity_link_id,
        )
        .where(
            CatalogCommunityEvidence.generation_id == generation_id,
            CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.ACTIVE,
            CatalogCommunityIdentityLink.generation_id == generation_id,
            CatalogCommunityIdentityLink.catalog_id.in_(catalog_ids),
        )
    ).all()
    if not rows:
        return set()
    by_key: dict[str, set[str]] = {}
    unsafe = set()
    for evidence, link in rows:
        try:
            by_key.setdefault(
                community_evidence_independence_key_for(evidence, link), set()
            ).add(link.catalog_id)
        except (KeyError, TypeError, ValueError):
            unsafe.add(link.catalog_id)
    if not by_key:
        return unsafe
    for key in unsafe_independence_keys(session, namespace, generation_id, set(by_key)):
        unsafe.update(by_key.get(key, set()))
    return unsafe


def withdrawal_index_complete(session: Session) -> bool:
    """A missing or uninterpretable withdrawal index is an unknown, not absence."""
    from handler.metadata_catalog.retraction_generation import (
        effective_withdrawal_generation,
    )

    relevant = effective_withdrawal_generation()
    has_tombstones = exists(
        select(CatalogCommunityEvidence.id).where(
            CatalogCommunityEvidence.generation_id == CatalogGeneration.id,
            CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.TOMBSTONED,
            CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
        )
    )
    incomplete = session.scalar(
        select(CatalogGeneration.id)
        .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
        .outerjoin(
            CatalogEvidenceIndexBuild,
            CatalogEvidenceIndexBuild.generation_id == CatalogGeneration.id,
        )
        .where(
            relevant,
            has_tombstones,
            or_(
                CatalogEvidenceIndexBuild.generation_id.is_(None),
                CatalogEvidenceIndexBuild.state != "ready",
            ),
        )
        .limit(1)
    )
    if incomplete is not None:
        return False
    unknown = session.scalar(
        select(CatalogEvidenceIndex.id)
        .join(
            CatalogGeneration,
            CatalogGeneration.id == CatalogEvidenceIndex.generation_id,
        )
        .join(
            CatalogCommunityEvidence,
            CatalogCommunityEvidence.id == CatalogEvidenceIndex.id,
        )
        .where(
            relevant,
            CatalogEvidenceIndex.evidence_state == "tombstoned",
            CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
            or_(
                CatalogEvidenceIndex.retracted_evidence_key.is_(None),
                CatalogEvidenceIndex.independence_key.is_(None),
            ),
        )
        .limit(1)
    )
    if unknown is not None:
        return False
    return True


def unsafe_independence_keys(
    session: Session, namespace: str, generation_id: int, keys: set[str]
) -> set[str]:
    """Treat unindexed relevant tombstones as unknown, never as absent."""
    if not keys:
        return set()
    if not withdrawal_index_complete(session):
        return set(keys)
    return indexed_withdrawn_keys(session, keys)


def indexed_withdrawn_keys(session: Session, keys: set[str]) -> set[str]:
    """Look up a bounded candidate page after index completeness was checked."""
    if not keys:
        return set()
    from handler.metadata_catalog.retraction_generation import (
        effective_withdrawal_generation,
    )

    relevant = effective_withdrawal_generation()
    found: set[str] = set()
    after_id = 0
    while True:
        rows = session.execute(
            select(
                CatalogEvidenceIndex.id,
                CatalogEvidenceIndex.independence_key,
                CatalogCommunityEvidence,
                CatalogCommunityIdentityLink,
                CatalogRelease.namespace,
            )
            .join(
                CatalogGeneration,
                CatalogGeneration.id == CatalogEvidenceIndex.generation_id,
            )
            .join(CatalogRelease, CatalogRelease.id == CatalogGeneration.release_id)
            .join(
                CatalogCommunityEvidence,
                CatalogCommunityEvidence.id == CatalogEvidenceIndex.id,
            )
            .join(
                CatalogCommunityIdentityLink,
                CatalogCommunityIdentityLink.id
                == CatalogCommunityEvidence.identity_link_id,
            )
            .where(
                relevant,
                CatalogEvidenceIndex.evidence_state == "tombstoned",
                CatalogEvidenceIndex.retracted_evidence_key.is_not(None),
                CatalogEvidenceIndex.independence_key.in_(keys),
                CatalogEvidenceIndex.id > after_id,
            )
            .order_by(CatalogEvidenceIndex.id)
            .limit(100)
        ).all()
        if not rows:
            break
        after_id = rows[-1][0]
        for _, key, evidence, identity, namespace in rows:
            if key and _is_semantic_retraction(evidence, identity, namespace):
                found.add(key)
        if found == keys:
            break
    return found
