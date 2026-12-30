"""Read-only precedence boundary for local and approved community evidence."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select

from handler.database.base_handler import sync_session
from handler.metadata_catalog.community_evidence_projection import (
    CatalogCommunityExactReference,
    get_active_community_exact_reference,
)
from handler.metadata_catalog.editorial_namespace_revision import GLOBAL_PROJECTION_KEY
from handler.metadata_catalog.provider_namespaces import SEARCH_PROVIDER_NAMESPACES
from handler.metadata_catalog.rom_resolution import (
    CatalogCommunityEvidenceSuggestion,
    get_active_community_evidence_snapshot,
)
from models.metadata_catalog import CatalogGeneration, CatalogRelease
from models.metadata_catalog_revision import CatalogEditorialNamespaceRevision

from .candidates import LearningCandidate

COMMUNITY_PROVIDER_NAMESPACES = SEARCH_PROVIDER_NAMESPACES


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
    community_generations: tuple[tuple[int | None, int, str | None], ...]
    community_exact_references: tuple[CatalogCommunityExactReference, ...]
    community_exact_reason: str
    community_exact_tokens: tuple[tuple[int | None, int, str | None], ...]
    evidence: tuple[MergedEvidence, ...]

    @property
    def cache_token(self) -> tuple[object, ...]:
        return (
            self.personal_derived_state_version,
            *self.community_generations,
            "community_exact_reference",
            *self.community_exact_tokens,
        )


class LearningEvidenceMerger:
    """Merge local evidence before catalog suggestions without mutating either store."""

    def snapshot(
        self,
        *,
        personal_candidates: tuple[LearningCandidate, ...],
        personal_derived_state_version: int,
        platform_key: str,
        source_context: str = "",
    ) -> MergedEvidenceSnapshot:
        personal = tuple(self._personal(candidate) for candidate in personal_candidates)
        community, versions = self._community(platform_key, personal)
        exact_references, exact_reason, exact_tokens = self._community_exact_references(
            platform_key, source_context
        )
        return MergedEvidenceSnapshot(
            personal_derived_state_version=personal_derived_state_version,
            community_generations=versions,
            community_exact_references=exact_references,
            community_exact_reason=exact_reason,
            community_exact_tokens=exact_tokens,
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
        self, platform_key: str, personal: tuple[MergedEvidence, ...]
    ) -> tuple[
        tuple[MergedEvidence, ...], tuple[tuple[int | None, int, str | None], ...]
    ]:
        """Read active releases only, grouping repeated upstream observations."""
        evidence: list[MergedEvidence] = []
        versions: list[tuple[int | None, int, str | None]] = []
        with sync_session() as session:
            if session.get_bind().dialect.name != "sqlite":
                session.connection(
                    execution_options={"isolation_level": "REPEATABLE READ"}
                )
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
                        (
                            snapshot.generation_id,
                            snapshot.community_projection_version,
                            snapshot.validity_boundary,
                        )
                    )
                    evidence.extend(
                        self._community_entry(item) for item in snapshot.suggestions
                    )
            lifecycle_version = session.scalar(
                select(func.max(CatalogGeneration.community_projection_version))
            )
            if lifecycle_version is not None:
                versions.append((None, lifecycle_version, None))
            index_version = session.get(
                CatalogEditorialNamespaceRevision, GLOBAL_PROJECTION_KEY
            )
            versions.append(
                (
                    None,
                    index_version.revision if index_version else 0,
                    "withdrawal-index",
                )
            )
        evidence = [
            item
            for item in evidence
            if not any(
                self._contradicts(personal_item, item) for personal_item in personal
            )
        ]
        unique = {item.independence_key: item for item in evidence}
        return tuple(unique[key] for key in sorted(unique)), tuple(
            sorted(set(versions), key=self._community_version_sort_key)
        )

    @staticmethod
    def _community_exact_references(platform_key: str, source_context: str) -> tuple[
        tuple[CatalogCommunityExactReference, ...],
        str,
        tuple[tuple[int | None, int, str | None], ...],
    ]:
        """Read Community targets without promoting them into local evidence."""
        references: list[CatalogCommunityExactReference] = []
        reasons: list[str] = []
        tokens: list[tuple[int | None, int, str | None]] = []
        with sync_session() as session:
            if session.get_bind().dialect.name != "sqlite":
                session.connection(
                    execution_options={"isolation_level": "REPEATABLE READ"}
                )
            namespaces = tuple(
                session.scalars(select(CatalogRelease.namespace).distinct()).all()
            )
            for namespace in namespaces:
                projection = get_active_community_exact_reference(
                    session,
                    namespace=namespace,
                    platform_key=platform_key,
                    source_context=source_context,
                )
                tokens.append(projection.cache_token)
                reasons.append(projection.reason)
                references.extend(projection.references)
            lifecycle_version = session.scalar(
                select(func.max(CatalogGeneration.community_projection_version))
            )
            if lifecycle_version is not None:
                tokens.append((None, lifecycle_version, None))
            index_version = session.get(
                CatalogEditorialNamespaceRevision, GLOBAL_PROJECTION_KEY
            )
            tokens.append(
                (
                    None,
                    index_version.revision if index_version else 0,
                    "withdrawal-index",
                )
            )
        unique_references = {
            (
                item.catalog_id,
                item.provider_namespace,
                item.provider_id,
            ): item
            for item in references
        }
        ordered_tokens = tuple(
            sorted(set(tokens), key=LearningEvidenceMerger._community_version_sort_key)
        )
        reason = LearningEvidenceMerger._exact_reason(reasons)
        if reason in {
            "unsupported_provider",
            "ambiguous_community_reference",
            "withdrawal_index_unavailable",
        }:
            return (), reason, ordered_tokens
        ordered_references = tuple(
            unique_references[key] for key in sorted(unique_references)
        )
        if not ordered_references:
            return (), reason, ordered_tokens
        identities = {
            (item.catalog_id, item.platform_key) for item in ordered_references
        }
        providers = {
            item.provider_namespace: item.provider_id for item in ordered_references
        }
        if len(identities) != 1 or len(providers) != len(ordered_references):
            return (), "ambiguous_community_reference", ordered_tokens
        return ordered_references, "community_exact_reference", ordered_tokens

    @staticmethod
    def _exact_reason(reasons: list[str]) -> str:
        """Prefer actionable fail-open reasons without exposing catalog payloads."""
        for reason in (
            "withdrawal_index_unavailable",
            "unsupported_provider",
            "ambiguous_community_reference",
            "missing_source_context",
        ):
            if reason in reasons:
                return reason
        return "no_exact_community_reference"

    @staticmethod
    def _community_version_sort_key(
        version: tuple[int | None, int, str | None],
    ) -> tuple[bool, int, int, str]:
        """Order the lifecycle marker without comparing its null generation ID."""
        generation_id, projection_version, validity_boundary = version
        return (
            generation_id is None,
            generation_id if generation_id is not None else -1,
            projection_version,
            validity_boundary or "",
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
            independence_key=f"community:{item.independence_key}",
            origin="community",
        )

    @staticmethod
    def _contradicts(personal: MergedEvidence, community: MergedEvidence) -> bool:
        """Keep community evidence unless one active local choice conflicts in context."""
        personal_context = LearningEvidenceMerger._context_key(personal.source_context)
        return (
            personal.provider == community.provider
            and personal.provider_id != community.provider_id
            and bool(personal_context)
            and personal_context
            == LearningEvidenceMerger._context_key(community.source_context)
        )

    @staticmethod
    def _context_key(value: str) -> str:
        """Normalize only spacing and case for a conservative conflict key."""
        return " ".join(value.split()).casefold()
