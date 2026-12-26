"""Active catalog-community evidence projection for metadata search consumers."""

from __future__ import annotations

from collections.abc import Set
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata_catalog.community_retractions import (
    community_evidence_independence_key_for,
    get_effective_community_retraction_independence_keys,
    get_valid_generation_retraction_keys,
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


@dataclass(frozen=True)
class CatalogCommunityExactReference:
    """A uniquely corroborated provider fetch target from catalog provenance.

    Imported Community evidence is read-only provenance. It can nominate only
    one provider-qualified fetch target after exact corroboration; it never
    becomes a personal confirmation, ROM assignment, or provider validation.
    """

    catalog_id: str
    platform_key: str
    provider_namespace: str
    provider_id: str
    generation_id: int
    community_projection_version: int
    validity_boundary: str | None
    evidence_key: str
    context_digest: str
    origin: str = "community"


@dataclass(frozen=True)
class CatalogCommunityExactReferenceProjection:
    """A fail-closed exact-reference result and its stable attribution reason."""

    references: tuple[CatalogCommunityExactReference, ...]
    reason: str
    generation_id: int | None
    community_projection_version: int
    validity_boundary: str | None

    @property
    def cache_token(self) -> tuple[int | None, int, str | None]:
        """Invalidate consumers whenever catalog lifecycle state changes."""
        return (
            self.generation_id,
            self.community_projection_version,
            self.validity_boundary,
        )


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
    retracted_keys = get_valid_generation_retraction_keys(
        session,
        generation_id=generation.id,
        dataset_namespace=namespace,
    )
    effective_retraction_keys = get_effective_community_retraction_independence_keys(
        session,
        namespace=namespace,
        generation_id=generation.id,
    )
    if retracted_independence_keys is not None:
        effective_retraction_keys.update(retracted_independence_keys)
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
            retracted_independence_keys=effective_retraction_keys,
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


def get_active_community_exact_reference(
    session: Session,
    *,
    namespace: str,
    platform_key: str,
    source_context: str,
    now: datetime | None = None,
    retracted_independence_keys: Set[str] | None = None,
) -> CatalogCommunityExactReferenceProjection:
    """Project one exact Community target without widening catalog authority.

    This boundary only nominates a later provider fetch. The provider must still
    validate it before metadata can affect a ROM.

    The input must equal the portable source context after only case and spacing
    normalization. In particular, region, language, edition, serial, and sequel
    remain protected identity signals instead of title-search hints.
    """
    if not _canonical_source_context(source_context):
        return CatalogCommunityExactReferenceProjection(
            (), "missing_source_context", None, 0, None
        )
    # Import lazily: metadata learning reads this projection during its own
    # package initialization, while the parser itself is a pure shared helper.
    from handler.metadata.learning.features import community_context_matches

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
        return CatalogCommunityExactReferenceProjection(
            (), "missing_active_generation", None, 0, None
        )

    retracted_keys = get_valid_generation_retraction_keys(
        session,
        generation_id=generation.id,
        dataset_namespace=namespace,
    )
    effective_retraction_keys = get_effective_community_retraction_independence_keys(
        session,
        namespace=namespace,
        generation_id=generation.id,
    )
    if retracted_independence_keys is not None:
        effective_retraction_keys.update(retracted_independence_keys)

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
            CatalogCommunityEvidence.state == CatalogCommunityEvidenceState.ACTIVE,
        )
        .order_by(CatalogCommunityEvidence.evidence_key)
    )
    matches: list[CatalogCommunityEvidenceSuggestion] = []
    boundaries: list[str] = []
    unsupported_match = False
    for evidence, identity in rows:
        context_matches, _context_reason = community_context_matches(
            source_context, evidence.original_context
        )
        if not context_matches:
            continue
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
            retracted_independence_keys=effective_retraction_keys,
        ):
            continue
        try:
            provider_namespace = normalize_catalog_provider_namespace(
                evidence.provider_namespace
            )
            independence_key = community_evidence_independence_key_for(
                evidence, identity
            )
        except (KeyError, TypeError, ValueError):
            unsupported_match = True
            continue
        if (
            identity.platform_key != platform_key
            or identity.provider_namespace != evidence.provider_namespace
            or identity.provider_id != evidence.provider_id
        ):
            continue
        matches.append(
            CatalogCommunityEvidenceSuggestion(
                evidence_key=evidence.evidence_key,
                independence_key=independence_key,
                catalog_id=identity.catalog_id,
                identity_namespace=identity.identity_namespace,
                identity_value=identity.identity_value,
                platform_key=evidence.platform_key,
                provider_namespace=provider_namespace,
                provider_id=evidence.provider_id,
                original_context=evidence.original_context,
                aliases=tuple(evidence.aliases),
                revision=evidence.revision,
            )
        )
    validity_boundary = min(boundaries, default=None)
    if unsupported_match:
        return CatalogCommunityExactReferenceProjection(
            (),
            "unsupported_provider",
            generation.id,
            generation.community_projection_version,
            validity_boundary,
        )
    if not matches:
        return CatalogCommunityExactReferenceProjection(
            (),
            "no_exact_community_reference",
            generation.id,
            generation.community_projection_version,
            validity_boundary,
        )
    identities = {(item.catalog_id, item.platform_key) for item in matches}
    targets_by_provider: dict[str, set[str]] = {}
    for item in matches:
        targets_by_provider.setdefault(item.provider_namespace, set()).add(
            item.provider_id
        )
    if len(identities) != 1 or any(
        len(provider_ids) != 1 for provider_ids in targets_by_provider.values()
    ):
        return CatalogCommunityExactReferenceProjection(
            (),
            "ambiguous_community_reference",
            generation.id,
            generation.community_projection_version,
            validity_boundary,
        )
    selected_by_provider = {
        item.provider_namespace: item
        for item in matches
        if len(targets_by_provider[item.provider_namespace]) == 1
    }
    return CatalogCommunityExactReferenceProjection(
        tuple(
            CatalogCommunityExactReference(
                catalog_id=selected.catalog_id,
                platform_key=selected.platform_key,
                provider_namespace=selected.provider_namespace,
                provider_id=selected.provider_id,
                generation_id=generation.id,
                community_projection_version=generation.community_projection_version,
                validity_boundary=validity_boundary,
                evidence_key=selected.evidence_key,
                context_digest=sha256(
                    _canonical_source_context(source_context).encode("utf-8")
                ).hexdigest(),
            )
            for _provider, selected in sorted(selected_by_provider.items())
        ),
        "community_exact_reference",
        generation.id,
        generation.community_projection_version,
        validity_boundary,
    )


def _validity_timestamp(value: str | None) -> datetime | None:
    """Fail closed for legacy rows that predate the canonical package DTO."""
    if value is None:
        return None
    try:
        return parse_utc_timestamp(value)
    except ValueError:
        return None


def _canonical_source_context(value: object) -> str:
    """Keep exact context matching bounded to case and whitespace only."""
    if not isinstance(value, str):
        return ""
    return " ".join(value.split()).casefold()
