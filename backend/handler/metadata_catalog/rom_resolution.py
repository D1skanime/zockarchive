"""Read-only catalog projection for an already inventoried ROM."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.community_evidence_projection import (
    CatalogCommunityEvidenceSnapshot,
    CatalogCommunityEvidenceSuggestion,
    get_active_community_evidence_snapshot,
)
from handler.metadata_catalog.resolution import (
    ResolvedDescription,
    resolve_description,
    resolve_value,
)
from models.metadata_catalog import (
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

__all__ = [
    "CatalogCommunityEvidenceSnapshot",
    "CatalogCommunityEvidenceSuggestion",
    "CatalogRomLinkStatus",
    "CatalogRomResolution",
    "get_active_community_evidence_snapshot",
    "get_component_link_status",
    "get_rom_link_status",
    "resolve_component_metadata",
    "resolve_rom_metadata",
]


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
