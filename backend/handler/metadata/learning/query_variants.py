"""Bounded, provider-safe query variants derived from merged evidence."""

from dataclasses import dataclass

from .evidence_merge import (
    COMMUNITY_PROVIDER_NAMESPACES,
    MergedEvidence,
    MergedEvidenceSnapshot,
)
from .features import (
    extract_features,
    has_meaningful_context_overlap,
    provider_safe_title,
    transliterated_title,
)


@dataclass(frozen=True)
class LearnedQueryVariant:
    """One bounded lookup input, never an identity or probability claim."""

    provider: str
    title: str
    index: int
    provenance: tuple[str, ...]


def build_query_variants(
    *,
    platform_id: int,
    normalized_lookup_key: str,
    source_context: str,
    snapshot: MergedEvidenceSnapshot,
    cache: dict[tuple[object, ...], LearnedQueryVariant],
) -> tuple[LearnedQueryVariant, ...]:
    """Build at most three durable lookup attempts for each eligible provider."""
    variants: list[LearnedQueryVariant] = []
    providers = set(COMMUNITY_PROVIDER_NAMESPACES)
    providers.update(item.provider for item in snapshot.evidence)
    original = provider_safe_title(source_context)
    for provider in sorted(providers):
        titles = [(original, ("original_provider_safe_title",))]
        ascii_title = transliterated_title(original)
        if ascii_title:
            titles.append((ascii_title, ("unicode_transliteration",)))
        learned = supported_transformation(source_context, provider, snapshot.evidence)
        if learned and learned not in {title for title, _ in titles}:
            titles.append((learned, ("independent_learned_transformation",)))
        for index, (title, provenance) in enumerate(titles[:3]):
            key = (
                platform_id,
                normalized_lookup_key,
                provider,
                index,
                *snapshot.cache_token,
            )
            variants.append(
                cache.setdefault(
                    key,
                    LearnedQueryVariant(provider, title, index, provenance),
                )
            )
    return tuple(variants)


def supported_transformation(
    source_context: str,
    provider: str,
    evidence: tuple[MergedEvidence, ...],
) -> str | None:
    """Return one independently corroborated provider title, or fail open."""
    matching = [item for item in evidence if item.provider == provider]
    by_target: dict[tuple[str, str], list[MergedEvidence]] = {}
    for item in matching:
        if not item.source_context or not item.selected_title:
            continue
        features = extract_features(source_context, item.source_context)
        if not all(
            (
                features.sequel_agrees,
                features.edition_agrees,
                features.serial_agrees,
                features.region_agrees,
                features.language_agrees,
            )
        ) or not has_meaningful_context_overlap(source_context, item.source_context):
            continue
        by_target.setdefault((item.provider_id, item.selected_title), []).append(item)
    supported = [
        (target, items)
        for target, items in by_target.items()
        if len({item.independence_key for item in items}) >= 2
    ]
    if len(supported) != 1:
        return None
    return provider_safe_title(supported[0][0][1]) or None
