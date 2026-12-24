"""Read-only catalog projection for an already inventoried ROM."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.package import (
    community_evidence_independence_key,
    legacy_evidence_key,
    parse_utc_timestamp,
)
from handler.metadata_catalog.provider_namespaces import (
    catalog_provider_namespaces_for_search,
    normalize_catalog_provider_namespace,
)
from handler.metadata_catalog.resolution import (
    ResolvedDescription,
    resolve_description,
    resolve_value,
)
from models.metadata_catalog import (
    CatalogCommunityEvidence,
    CatalogCommunityEvidenceState,
    CatalogCommunityIdentityLink,
    CatalogEntry,
    CatalogEntryState,
    CatalogGeneration,
    CatalogGenerationState,
    CatalogLinkState,
    CatalogLocalizedText,
    CatalogLocalLink,
    CatalogRelease,
)
from models.rom import Rom, RomComponent


@dataclass(frozen=True)
class CatalogRomResolution:
    """Read-only effective values guarded by an accepted active catalog link."""

    title: object | None
    title_source: str
    description: ResolvedDescription
    catalog_descriptions: dict[str, str]
    namespace: str | None
    catalog_id: str | None


@dataclass(frozen=True)
class CatalogRomLinkStatus:
    """A local link decision, including rejected links retained as evidence."""

    namespace: str
    catalog_id: str
    state: CatalogLinkState
    source: str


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
                CatalogCommunityEvidence.retracted_evidence_key.is_not(None),
            )
        )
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
        if _is_retracted_community_evidence(
            evidence,
            identity,
            dataset_namespace=namespace,
            retracted_keys=retracted_keys,
        ):
            continue
        try:
            independence_key = community_evidence_independence_key(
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


def _is_retracted_community_evidence(
    evidence: CatalogCommunityEvidence,
    identity: CatalogCommunityIdentityLink,
    *,
    dataset_namespace: str,
    retracted_keys: set[str | None],
) -> bool:
    """Preserve schema-2 withdrawals created before provider-key normalization.

    A package stores the supplied withdrawal hash verbatim.  The old semantic
    key used the external provenance spelling, while current evidence uses the
    scan-provider spelling.  Compare the old alias only while consuming the
    record, so provenance and newly staged evidence stay unchanged.
    """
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
    return bool(legacy_keys & retracted_keys)


def _validity_timestamp(value: str | None) -> datetime | None:
    """Fail closed for legacy rows that predate the canonical package DTO."""
    if value is None:
        return None
    try:
        return parse_utc_timestamp(value)
    except ValueError:
        return None


def get_rom_link_status(session: Session, rom: Rom) -> CatalogRomLinkStatus | None:
    """Return a persisted local decision without exposing package contents."""
    link = session.scalar(
        select(CatalogLocalLink).where(CatalogLocalLink.rom_id == rom.id)
    )
    if link is None:
        return None
    return CatalogRomLinkStatus(
        namespace=link.namespace,
        catalog_id=link.catalog_id,
        state=link.state,
        source=link.source,
    )


def get_component_link_status(
    session: Session, component: RomComponent
) -> CatalogRomLinkStatus | None:
    """Return a component decision without borrowing the parent ROM link."""
    link = session.scalar(
        select(CatalogLocalLink).where(CatalogLocalLink.component_id == component.id)
    )
    if link is None:
        return None
    return CatalogRomLinkStatus(
        namespace=link.namespace,
        catalog_id=link.catalog_id,
        state=link.state,
        source=link.source,
    )


def _provider_description_texts(rom: Rom) -> dict[str, str]:
    """Extract stored provider variants without making provider requests."""
    values: dict[str, str] = {}
    for metadata in (rom.ss_metadata, rom.steam_metadata):
        variants = (
            metadata.get("text_variants") if isinstance(metadata, Mapping) else None
        )
        if not isinstance(variants, Mapping):
            continue
        for raw_locale, variant in variants.items():
            if not isinstance(raw_locale, str) or not isinstance(variant, Mapping):
                continue
            summary = variant.get("summary")
            try:
                locale = normalize_locale(raw_locale)
            except ValueError:
                continue
            if isinstance(summary, str) and summary.strip():
                values.setdefault(locale, summary)
    if isinstance(rom.summary, str) and rom.summary.strip():
        values.setdefault("en", rom.summary)
    return values


def resolve_rom_metadata(
    session: Session, rom: Rom, *, requested_locale: str
) -> CatalogRomResolution:
    """Resolve one ROM through its accepted link and active generation only.

    This is strictly read-only. Missing, retired, rejected, or tombstoned catalog
    data falls through to the existing local/provider value.
    """
    locale = normalize_locale(requested_locale)
    link_and_entry = session.execute(
        select(CatalogLocalLink, CatalogEntry)
        .join(
            CatalogRelease,
            CatalogRelease.namespace == CatalogLocalLink.namespace,
        )
        .join(CatalogGeneration, CatalogGeneration.release_id == CatalogRelease.id)
        .join(
            CatalogEntry,
            (CatalogEntry.generation_id == CatalogGeneration.id)
            & (CatalogEntry.catalog_id == CatalogLocalLink.catalog_id),
        )
        .where(
            CatalogLocalLink.rom_id == rom.id,
            CatalogLocalLink.state == CatalogLinkState.ACCEPTED,
            CatalogRelease.namespace == CatalogLocalLink.namespace,
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            CatalogEntry.state == CatalogEntryState.ACTIVE,
        )
    ).first()
    local_metadata = (
        rom.manual_metadata if isinstance(rom.manual_metadata, Mapping) else {}
    )
    local_descriptions = local_metadata.get("descriptions")
    provider_texts = _provider_description_texts(rom)
    if link_and_entry is None:
        return CatalogRomResolution(
            title=resolve_value(
                local_is_explicit=bool(local_metadata.get("name")),
                local_value=rom.name,
                catalog_value=None,
                provider_value=rom.name,
            ),
            title_source="manual" if local_metadata.get("name") else "provider",
            description=resolve_description(
                requested_locale=locale,
                local_texts=(
                    local_descriptions
                    if isinstance(local_descriptions, Mapping)
                    else None
                ),
                catalog_texts=None,
                provider_texts=provider_texts,
                catalog_revision=None,
            ),
            catalog_descriptions={},
            namespace=None,
            catalog_id=None,
        )
    link, entry = link_and_entry
    texts = {
        normalize_locale(text.locale): text.value
        for text in session.scalars(
            select(CatalogLocalizedText).where(
                CatalogLocalizedText.entry_id == entry.id,
                CatalogLocalizedText.field.in_(("description", "summary")),
            )
        )
    }
    return CatalogRomResolution(
        title=resolve_value(
            local_is_explicit=bool(local_metadata.get("name")),
            local_value=rom.name,
            catalog_value=entry.title,
            provider_value=rom.name,
        ),
        title_source="manual" if local_metadata.get("name") else "catalog",
        description=resolve_description(
            requested_locale=locale,
            local_texts=(
                local_descriptions if isinstance(local_descriptions, Mapping) else None
            ),
            catalog_texts=texts,
            provider_texts=provider_texts,
            catalog_revision=entry.revision,
        ),
        catalog_descriptions=texts,
        namespace=link.namespace,
        catalog_id=link.catalog_id,
    )


def resolve_component_metadata(
    session: Session, component: RomComponent, *, requested_locale: str
) -> CatalogRomResolution:
    """Resolve a pre-existing component independently from its parent ROM."""
    locale = normalize_locale(requested_locale)
    metadata = component.component_metadata
    manual_metadata = (
        metadata.manual_metadata
        if metadata is not None and isinstance(metadata.manual_metadata, Mapping)
        else {}
    )
    local_descriptions = manual_metadata.get("descriptions")
    provider_texts = _component_provider_description_texts(metadata)
    link_and_entry = session.execute(
        select(CatalogLocalLink, CatalogEntry)
        .join(
            CatalogRelease,
            CatalogRelease.namespace == CatalogLocalLink.namespace,
        )
        .join(CatalogGeneration, CatalogGeneration.release_id == CatalogRelease.id)
        .join(
            CatalogEntry,
            (CatalogEntry.generation_id == CatalogGeneration.id)
            & (CatalogEntry.catalog_id == CatalogLocalLink.catalog_id),
        )
        .where(
            CatalogLocalLink.component_id == component.id,
            CatalogLocalLink.state == CatalogLinkState.ACCEPTED,
            CatalogGeneration.state == CatalogGenerationState.ACTIVE,
            CatalogEntry.state == CatalogEntryState.ACTIVE,
        )
    ).first()
    if link_and_entry is None:
        return CatalogRomResolution(
            title=metadata.name if metadata is not None else None,
            title_source="manual" if manual_metadata.get("name") else "provider",
            description=resolve_description(
                requested_locale=locale,
                local_texts=(
                    local_descriptions
                    if isinstance(local_descriptions, Mapping)
                    else None
                ),
                catalog_texts=None,
                provider_texts=provider_texts,
                catalog_revision=None,
            ),
            catalog_descriptions={},
            namespace=None,
            catalog_id=None,
        )
    link, entry = link_and_entry
    texts = {
        normalize_locale(text.locale): text.value
        for text in session.scalars(
            select(CatalogLocalizedText).where(
                CatalogLocalizedText.entry_id == entry.id,
                CatalogLocalizedText.field.in_(("description", "summary")),
            )
        )
    }
    return CatalogRomResolution(
        title=resolve_value(
            local_is_explicit=bool(manual_metadata.get("name")),
            local_value=metadata.name if metadata is not None else None,
            catalog_value=entry.title,
            provider_value=metadata.name if metadata is not None else None,
        ),
        title_source="manual" if manual_metadata.get("name") else "catalog",
        description=resolve_description(
            requested_locale=locale,
            local_texts=(
                local_descriptions if isinstance(local_descriptions, Mapping) else None
            ),
            catalog_texts=texts,
            provider_texts=provider_texts,
            catalog_revision=entry.revision,
        ),
        catalog_descriptions=texts,
        namespace=link.namespace,
        catalog_id=link.catalog_id,
    )


def _component_provider_description_texts(component_metadata: object) -> dict[str, str]:
    """Read persisted component provider text without triggering provider work."""
    if component_metadata is None:
        return {}
    steam_metadata = getattr(component_metadata, "steam_metadata", None)
    summary = getattr(component_metadata, "summary", None)
    values: dict[str, str] = {}
    variants = (
        steam_metadata.get("text_variants")
        if isinstance(steam_metadata, Mapping)
        else None
    )
    if isinstance(variants, Mapping):
        for raw_locale, variant in variants.items():
            if not isinstance(raw_locale, str) or not isinstance(variant, Mapping):
                continue
            summary_value = variant.get("summary")
            try:
                locale = normalize_locale(raw_locale)
            except ValueError:
                continue
            if isinstance(summary_value, str) and summary_value.strip():
                values.setdefault(locale, summary_value)
    if isinstance(summary, str) and summary.strip():
        values.setdefault("en", summary)
    return values
