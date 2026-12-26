"""Bounded, provider-safe query variants derived from merged evidence."""

from dataclasses import dataclass

from .evidence_merge import (
    COMMUNITY_PROVIDER_NAMESPACES,
    MergedEvidence,
    MergedEvidenceSnapshot,
)
from .features import (
    EDITION_WORDS,
    LANGUAGE_WORDS,
    REGION_WORDS,
    SERIAL_PATTERN,
    normalized_context,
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
    """Apply one corroborated local suffix grammar without reusing an identity."""
    source_tokens = tuple(normalized_context(source_context).split())
    if len(source_tokens) < 3:
        return None
    transformed_bases = _transformed_bases(source_tokens, provider, evidence)
    if len(transformed_bases) != 1:
        return None
    return provider_safe_title(" ".join(next(iter(transformed_bases)))) or None


def _transformed_bases(
    source_tokens: tuple[str, ...],
    provider: str,
    evidence: tuple[MergedEvidence, ...],
) -> set[tuple[str, ...]]:
    """Return only unambiguous bases from literal or region-variable grammar."""
    bases = {
        source_tokens[: -len(suffix)]
        for suffix in _supported_suffixes(provider, evidence)
        if len(source_tokens) > len(suffix) and source_tokens[-len(suffix) :] == suffix
    }
    for marker in _supported_region_markers(provider, evidence):
        if (
            len(source_tokens) < 3
            or source_tokens[-1] != marker
            or source_tokens[-2] not in REGION_WORDS
        ):
            continue
        bases.add(source_tokens[:-2])
    return bases


def _supported_suffixes(
    provider: str, evidence: tuple[MergedEvidence, ...]
) -> tuple[tuple[str, ...], ...]:
    """Learn only repeated trailing local labels from distinct game identities."""
    groups: dict[tuple[str, ...], list[tuple[MergedEvidence, tuple[str, ...]]]] = {}
    for item in evidence:
        if item.provider != provider:
            continue
        tokens = tuple(normalized_context(item.source_context).split())
        if len(tokens) < 3:
            continue
        for width in range(2, min(4, len(tokens) - 1) + 1):
            suffix = tokens[-width:]
            if _is_local_suffix(suffix, item.selected_title):
                groups.setdefault(suffix, []).append((item, tokens[:-width]))
    supported = [
        suffix
        for suffix, observations in groups.items()
        if _has_independent_game_support(observations)
    ]
    return tuple(sorted(supported, key=lambda suffix: (len(suffix), suffix)))


def _supported_region_markers(
    provider: str, evidence: tuple[MergedEvidence, ...]
) -> tuple[str, ...]:
    """Learn a terminal local marker when only its adjacent region varies."""
    groups: dict[str, list[tuple[MergedEvidence, tuple[str, ...]]]] = {}
    for item in evidence:
        if item.provider != provider:
            continue
        tokens = tuple(normalized_context(item.source_context).split())
        if len(tokens) < 3 or tokens[-2] not in REGION_WORDS:
            continue
        marker = tokens[-1]
        if _is_local_suffix((marker,), item.selected_title):
            groups.setdefault(marker, []).append((item, tokens[:-2]))
    return tuple(
        sorted(
            marker
            for marker, observations in groups.items()
            if _has_independent_game_support(observations)
        )
    )


def _has_independent_game_support(
    observations: list[tuple[MergedEvidence, tuple[str, ...]]],
) -> bool:
    """Require independent evidence for distinct source and selected games."""
    return (
        len({item.independence_key for item, _ in observations}) >= 2
        and len({base for _, base in observations}) >= 2
        and len(
            {
                normalized_context(item.selected_title)
                for item, _ in observations
                if item.selected_title
            }
        )
        >= 2
    )


def _is_local_suffix(suffix: tuple[str, ...], selected_title: str) -> bool:
    """Require an opaque terminal owner marker, not an edition or serial rewrite."""
    owner_marker = suffix[-1]
    selected_tokens = set(normalized_context(selected_title).split())
    return (
        owner_marker not in selected_tokens
        and not owner_marker.isdigit()
        and not any(token.isdigit() or token in EDITION_WORDS for token in suffix)
        and not any(token in LANGUAGE_WORDS for token in suffix)
        and not any(SERIAL_PATTERN.fullmatch(token) for token in suffix)
        and all(token not in selected_tokens for token in suffix[:-1])
    )
