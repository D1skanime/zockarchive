"""Community-evidence withdrawal policy across active catalog packages."""

from __future__ import annotations

from collections.abc import Set

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata_catalog.package import (
    community_evidence_independence_key,
    legacy_evidence_key,
)
from handler.metadata_catalog.provider_namespaces import (
    catalog_provider_namespaces_for_search,
    normalize_catalog_provider_namespace,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogRelease,
)


def is_retracted_community_evidence(
    evidence: CatalogCommunityEvidence,
    identity: CatalogCommunityIdentityLink,
    *,
    dataset_namespace: str,
    retracted_keys: set[str | None],
    retracted_independence_keys: Set[str],
) -> bool:
    """Keep local compatibility while honoring equivalent active withdrawals."""
    if evidence.evidence_key in retracted_keys:
        return True
    try:
        legacy_keys = {
            legacy_evidence_key(
                dataset_namespace,
                identity_namespace=identity.identity_namespace,
                identity_value=identity.identity_value,
                platform_key=evidence.platform_key,
                provider_namespace=provider_namespace,
                provider_id=evidence.provider_id,
                original_context=evidence.original_context,
                provenance_source_namespace=evidence.provenance["source_namespace"],
                provenance_source_release=evidence.provenance["source_release"],
                revision=evidence.revision,
            )
            for provider_namespace in catalog_provider_namespaces_for_search(
                normalize_catalog_provider_namespace(evidence.provider_namespace)
            )
        }
    except (KeyError, TypeError, ValueError):
        return True
    if legacy_keys & retracted_keys:
        return True
    try:
        return (
            community_evidence_independence_key_for(evidence, identity)
            in retracted_independence_keys
        )
    except (KeyError, TypeError, ValueError):
        return True


def get_active_community_retraction_independence_keys(session: Session) -> set[str]:
    """Return active withdrawals by their upstream semantic identity.

    Package-local keys continue to isolate release activation and rollback. A
    withdrawal also applies to an upstream-identical active copy in another
    package, including a copy imported after the withdrawal.
    """
    rows = session.execute(
        select(
            CatalogCommunityEvidence,
            CatalogCommunityIdentityLink,
            CatalogRelease.namespace,
        )
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityEvidence.identity_link_id
            == CatalogCommunityIdentityLink.id,
        )
        .join(
            CatalogGeneration,
            CatalogCommunityEvidence.generation_id == CatalogGeneration.id,
        )
        .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
        .where(
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.TOMBSTONED,
            CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
        )
    )
    keys: set[str] = set()
    for evidence, identity, dataset_namespace in rows:
        if not _is_semantic_retraction(evidence, identity, dataset_namespace):
            continue
        try:
            keys.add(community_evidence_independence_key_for(evidence, identity))
        except (KeyError, TypeError, ValueError):
            continue
    return keys


def get_effective_community_retraction_independence_keys(
    session: Session,
    *,
    namespace: str,
    generation_id: int,
) -> set[str]:
    """Keep valid later withdrawals effective when an older release is selected.

    A rollback selects an immutable older projection, but it must not undo a
    withdrawal recorded by a later generation in that namespace.  Active
    withdrawals from other namespaces retain their existing cross-package
    behaviour; retired rows are deliberately considered only for generations
    created after the selected local projection.
    """
    keys = get_active_community_retraction_independence_keys(session)
    rows = session.execute(
        select(
            CatalogCommunityEvidence,
            CatalogCommunityIdentityLink,
            CatalogRelease.namespace,
        )
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityEvidence.identity_link_id
            == CatalogCommunityIdentityLink.id,
        )
        .join(
            CatalogGeneration,
            CatalogCommunityEvidence.generation_id == CatalogGeneration.id,
        )
        .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
        .where(
            CatalogRelease.namespace == namespace,
            CatalogGeneration.id > generation_id,
            CatalogGeneration.state.in_(
                (CatalogGenerationState.ACTIVE, CatalogGenerationState.RETIRED)
            ),
            CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.TOMBSTONED,
            CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
        )
    )
    for evidence, identity, dataset_namespace in rows:
        if not _is_semantic_retraction(evidence, identity, dataset_namespace):
            continue
        try:
            keys.add(community_evidence_independence_key_for(evidence, identity))
        except (KeyError, TypeError, ValueError):
            continue
    return keys


def get_valid_generation_retraction_keys(
    session: Session, *, generation_id: int, dataset_namespace: str
) -> set[str | None]:
    """Return only tombstone keys that match their declared semantic target."""
    rows = session.execute(
        select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityEvidence.identity_link_id
            == CatalogCommunityIdentityLink.id,
        )
        .where(
            CatalogCommunityEvidence.generation_id == generation_id,
            CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.TOMBSTONED,
            CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
        )
    )
    return {
        evidence.retracted_evidence_key
        for evidence, identity in rows
        if _is_semantic_retraction(evidence, identity, dataset_namespace)
        and evidence.retracted_evidence_key is not None
    }


def community_evidence_independence_key_for(
    evidence: CatalogCommunityEvidence, identity: CatalogCommunityIdentityLink
) -> str:
    """Map stored evidence to its package-independent upstream correlation key."""
    return community_evidence_independence_key(
        identity_namespace=identity.identity_namespace,
        identity_value=identity.identity_value,
        platform_key=evidence.platform_key,
        provider_namespace=evidence.provider_namespace,
        provider_id=evidence.provider_id,
        original_context=evidence.original_context,
        provenance_source_namespace=evidence.provenance["source_namespace"],
        provenance_source_release=evidence.provenance["source_release"],
        revision=evidence.revision,
    )


def _is_semantic_retraction(
    evidence: CatalogCommunityEvidence,
    identity: CatalogCommunityIdentityLink,
    dataset_namespace: str,
) -> bool:
    """Require a package-local key alias before suppressing other packages."""
    if evidence.retracted_evidence_key == evidence.evidence_key:
        return True
    try:
        provider_namespaces = catalog_provider_namespaces_for_search(
            normalize_catalog_provider_namespace(evidence.provider_namespace)
        )
        legacy_keys = {
            legacy_evidence_key(
                dataset_namespace,
                identity_namespace=identity.identity_namespace,
                identity_value=identity.identity_value,
                platform_key=evidence.platform_key,
                provider_namespace=provider_namespace,
                provider_id=evidence.provider_id,
                original_context=evidence.original_context,
                provenance_source_namespace=evidence.provenance["source_namespace"],
                provenance_source_release=evidence.provenance["source_release"],
                revision=evidence.revision,
            )
            for provider_namespace in provider_namespaces
        }
    except (KeyError, TypeError, ValueError):
        return False
    return evidence.retracted_evidence_key in legacy_keys
