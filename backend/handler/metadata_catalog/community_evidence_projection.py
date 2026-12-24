"""Active catalog-community evidence projection for metadata search consumers."""

from __future__ import annotations

from collections.abc import Set
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata_catalog.community_retractions import (
    community_evidence_independence_key_for,
    get_active_community_retraction_independence_keys,
    is_retracted_community_evidence,
)
from handler.metadata_catalog.package import parse_utc_timestamp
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


@dataclass(frozen=True)
class CatalogCommunityEvidenceSuggestion:
    """One lower-priority, provider-qualified community search suggestion."""

    evidence_key: str
    independence_key: str
    catalog_id: str
    identity_namespace: str
    identity_value: str
    platform_key: str
    provider_namespace: str
    provider_id: str
    original_context: dict[str, object]
    aliases: tuple[str, ...]
    revision: int


@dataclass(frozen=True)
class CatalogCommunityEvidenceSnapshot:
    """Immutable active-generation evidence and the cache invalidation token."""

    generation_id: int | None
    community_projection_version: int
    validity_boundary: str | None
    suggestions: tuple[CatalogCommunityEvidenceSuggestion, ...]


def get_active_community_evidence_snapshot(
    session: Session,
    *,
    namespace: str,
    platform_key: str,
    provider_namespace: str,
    now: datetime | None = None,
    retracted_independence_keys: Set[str] | None = None,
) -> CatalogCommunityEvidenceSnapshot:
    """Read only active catalog evidence, never personal learning projections.

    Consumers must include the returned generation, projection version, and
    validity boundary in their cache key. Retractions, conflicted records, and
    evidence outside its UTC validity window are excluded before they can
    become search variants or identifiers.
    """
    search_provider = normalize_catalog_provider_namespace(provider_namespace)
    stored_provider_namespaces = catalog_provider_namespaces_for_search(search_provider)
    current_time = now.astimezone(UTC) if now else datetime.now(UTC)
    generation = session.scalar(
        select(CatalogGeneration)
        .join(CatalogRelease, CatalogGeneration.release_id == CatalogRelease.id)
        .where(
            CatalogRelease.namespace == namespace,
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
        )
    )
    if generation is None:
        return CatalogCommunityEvidenceSnapshot(None, 0, None, ())
    retracted_keys = set(
        session.scalars(
            select(CatalogCommunityEvidence.retracted_evidence_key).where(
                CatalogCommunityEvidence.generation_id == generation.id,
                CatalogCommunityEvidence.state
                == CatalogCommunityEvidenceState.TOMBSTONED,
                CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
            )
        )
    )
    if retracted_independence_keys is None:
        retracted_independence_keys = get_active_community_retraction_independence_keys(
            session
        )
    rows = session.execute(
        select(CatalogCommunityEvidence, CatalogCommunityIdentityLink)
        .join(
            CatalogCommunityIdentityLink,
            CatalogCommunityEvidence.identity_link_id
            == CatalogCommunityIdentityLink.id,
        )
        .where(
            CatalogCommunityEvidence.generation_id == generation.id,
            CatalogCommunityEvidence.platform_key == platform_key,
            CatalogCommunityEvidence.provider_namespace.in_(stored_provider_namespaces),
            CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.ACTIVE,
        )
        .order_by(CatalogCommunityEvidence.evidence_key)
    )
    suggestions: list[CatalogCommunityEvidenceSuggestion] = []
    boundaries: list[str] = []
    for evidence, identity in rows:
        valid_from = _validity_timestamp(evidence.valid_from)
        valid_until = _validity_timestamp(evidence.valid_until)
        if (evidence.valid_from and valid_from is None) or (
            evidence.valid_until and valid_until is None
        ):
            continue
        if valid_from and valid_from > current_time:
            boundaries.append(evidence.valid_from)
            continue
        if valid_until and valid_until <= current_time:
            continue
        if valid_until:
            boundaries.append(evidence.valid_until)
        if is_retracted_community_evidence(
            evidence,
            identity,
            dataset_namespace=namespace,
            retracted_keys=retracted_keys,
            retracted_independence_keys=retracted_independence_keys,
        ):
            continue
        try:
            independence_key = community_evidence_independence_key_for(
                evidence, identity
            )
        except (KeyError, TypeError, ValueError):
            continue
        suggestions.append(
            CatalogCommunityEvidenceSuggestion(
                evidence_key=evidence.evidence_key,
                independence_key=independence_key,
                catalog_id=identity.catalog_id,
                identity_namespace=identity.identity_namespace,
                identity_value=identity.identity_value,
                platform_key=evidence.platform_key,
                provider_namespace=search_provider,
                provider_id=evidence.provider_id,
                original_context=evidence.original_context,
                aliases=tuple(evidence.aliases),
                revision=evidence.revision,
            )
        )
    return CatalogCommunityEvidenceSnapshot(
        generation.id,
        generation.community_projection_version,
        min(boundaries, default=None),
        tuple(suggestions),
    )


def _validity_timestamp(value: str | None) -> datetime | None:
    """Fail closed for legacy rows that predate the canonical package DTO."""
    if value is None:
        return None
    try:
        return parse_utc_timestamp(value)
    except ValueError:
        return None
