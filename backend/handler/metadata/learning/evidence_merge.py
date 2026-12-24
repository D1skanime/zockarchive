"""Read-only precedence boundary for local and approved community evidence."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.rom_resolution import (
    CatalogCommunityEvidenceSuggestion,
    get_active_community_evidence_snapshot,
)
from models.metadata_catalog import CatalogGeneration, CatalogRelease

from .candidates import LearningCandidate

COMMUNITY_PROVIDER_NAMESPACES = ("igdb", "launchbox", "moby", "ss")


@dataclass(frozen=True)
class MergedEvidence:
    """One auditable, provider-qualified input to query transformation."""

    provider: str
    provider_id: str
    source_context: str
    selected_title: str
    aliases: tuple[str, ...]
    independence_key: str
    origin: str


@dataclass(frozen=True)
class MergedEvidenceSnapshot:
    """A versioned read-only view that must fail open on any token change."""

    personal_derived_state_version: int
    community_generations: tuple[tuple[int | None, int], ...]
    evidence: tuple[MergedEvidence, ...]

    @property
    def cache_token(self) -> tuple[object, ...]:
        return (self.personal_derived_state_version, *self.community_generations)


class LearningEvidenceMerger:
    """Merge local evidence before catalog suggestions without mutating either store."""

    def snapshot(
        self,
        *,
        personal_candidates: tuple[LearningCandidate, ...],
        personal_derived_state_version: int,
        platform_key: str,
    ) -> MergedEvidenceSnapshot:
        personal = tuple(self._personal(candidate) for candidate in personal_candidates)
        personal_providers = {evidence.provider for evidence in personal}
        community, versions = self._community(platform_key, personal_providers)
        return MergedEvidenceSnapshot(
            personal_derived_state_version=personal_derived_state_version,
            community_generations=versions,
            evidence=(*personal, *community),
        )

    @staticmethod
    def _personal(candidate: LearningCandidate) -> MergedEvidence:
        return MergedEvidence(
            provider=candidate.provider,
            provider_id=candidate.provider_id,
            source_context=candidate.source_context,
            selected_title=candidate.selected_title,
            aliases=(),
            independence_key=(
                f"personal:{candidate.platform_id}:{candidate.source_context}:"
                f"{candidate.provider}:{candidate.provider_id}"
            ),
            origin="personal",
        )

    def _community(
        self, platform_key: str, personal_providers: set[str]
    ) -> tuple[tuple[MergedEvidence, ...], tuple[tuple[int | None, int], ...]]:
        """Read active releases only, grouping repeated imports by package evidence key."""
        evidence: list[MergedEvidence] = []
        versions: list[tuple[int | None, int]] = []
        with sync_session() as session:
            namespaces = tuple(
                session.scalars(select(CatalogRelease.namespace).distinct()).all()
            )
            for namespace in namespaces:
                for provider in COMMUNITY_PROVIDER_NAMESPACES:
                    snapshot = get_active_community_evidence_snapshot(
                        session,
                        namespace=namespace,
                        platform_key=platform_key,
                        provider_namespace=provider,
                    )
                    versions.append(
                        (snapshot.generation_id, snapshot.community_projection_version)
                    )
                    if provider in personal_providers:
                        continue
                    evidence.extend(
                        self._community_entry(item) for item in snapshot.suggestions
                    )
            lifecycle_version = session.scalar(
                select(func.max(CatalogGeneration.community_projection_version))
            )
            if lifecycle_version is not None:
                versions.append((None, lifecycle_version))
        unique = {item.independence_key: item for item in evidence}
        return tuple(unique[key] for key in sorted(unique)), tuple(
            sorted(set(versions))
        )

    @staticmethod
    def _community_entry(item: CatalogCommunityEvidenceSuggestion) -> MergedEvidence:
        title = item.original_context.get("title")
        source_context = " ".join(
            value
            for key in ("title", "region", "language", "serial", "edition", "sequel")
            if isinstance((value := item.original_context.get(key)), str)
        )
        selected_title = item.aliases[0] if item.aliases else title
        if not isinstance(selected_title, str):
            selected_title = ""
        return MergedEvidence(
            provider=item.provider_namespace,
            provider_id=item.provider_id,
            source_context=source_context,
            selected_title=selected_title,
            aliases=item.aliases,
            independence_key=f"community:{item.evidence_key}",
            origin="community",
        )
