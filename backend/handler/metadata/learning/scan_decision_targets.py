"""Provider-qualified target lookup for conservative scan decisions.

The helpers preserve legacy repository doubles while keeping malformed and
ambiguous evidence from becoming an actionable provider target.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .scan_decision_models import ProviderQualifiedTarget, ScanSourceEvidence

if TYPE_CHECKING:
    from .repository import MetadataLearningRepository


def exact_links_for(
    repository: MetadataLearningRepository, source: ScanSourceEvidence
) -> tuple[object, ...]:
    """Read provider-qualified links, retaining legacy test-double support."""
    exact_links = getattr(repository, "exact_links", None)
    if callable(exact_links):
        return tuple(
            exact_links(
                platform_id=source.platform_id,
                source_context=source.original_source_context,
            )
        )
    exact = repository.exact_link(
        platform_id=source.platform_id,
        source_context=source.original_source_context,
    )
    return (exact,) if exact is not None else ()


def provider_qualified_exact_targets(
    links: tuple[object, ...],
) -> tuple[ProviderQualifiedTarget, ...]:
    """Keep exactly one active target per provider, otherwise fail open."""
    targets_by_provider: dict[str, set[str]] = {}
    for link in links:
        provider = getattr(link, "provider", None)
        provider_id = getattr(link, "provider_id", None)
        if not isinstance(provider, str) or not isinstance(provider_id, str):
            continue
        targets_by_provider.setdefault(provider, set()).add(provider_id)
    return tuple(
        ProviderQualifiedTarget(provider, next(iter(provider_ids)))
        for provider, provider_ids in sorted(targets_by_provider.items())
        if len(provider_ids) == 1
    )


def community_exact_targets(
    references: tuple[object, ...], reason: str
) -> tuple[tuple[ProviderQualifiedTarget, ...], str | None]:
    """Keep one provider-qualified Community target per proven identity."""
    if not references:
        if reason in {
            "unsupported_provider",
            "ambiguous_community_reference",
            "withdrawal_index_unavailable",
        }:
            return (), reason
        return (), None
    targets_by_provider: dict[str, set[str]] = {}
    for reference in references:
        provider = getattr(reference, "provider_namespace", None)
        provider_id = getattr(reference, "provider_id", None)
        if not isinstance(provider, str) or not isinstance(provider_id, str):
            return (), "invalid_community_reference"
        if not provider or not provider_id:
            return (), "invalid_community_reference"
        targets_by_provider.setdefault(provider, set()).add(provider_id)
    if any(len(provider_ids) != 1 for provider_ids in targets_by_provider.values()):
        return (), "ambiguous_community_reference"
    return (
        tuple(
            ProviderQualifiedTarget(provider, next(iter(provider_ids)))
            for provider, provider_ids in sorted(targets_by_provider.items())
        ),
        None,
    )
