"""Bounded, provider-safe query variants derived from merged evidence."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, fields, is_dataclass
from sys import getsizeof
from threading import RLock
from typing import TYPE_CHECKING, Generic, TypeVar

from .features import (
    EDITION_WORDS,
    LANGUAGE_WORDS,
    REGION_WORDS,
    SERIAL_PATTERN,
    normalized_context,
    provider_safe_title,
    transliterated_title,
)

if TYPE_CHECKING:
    from .evidence_merge import MergedEvidence, MergedEvidenceSnapshot

CachedValue = TypeVar("CachedValue")


class BoundedLearningCache(Generic[CachedValue]):
    """Keep process-local learning output within explicit LRU resource bounds."""

    def __init__(self, *, entry_limit: int, byte_limit: int) -> None:
        self._entry_limit = entry_limit
        self._byte_limit = byte_limit
        self._entries: OrderedDict[tuple[object, ...], tuple[CachedValue, int]] = (
            OrderedDict()
        )
        self._current_bytes = 0
        self._peak_entries = 0
        self._peak_bytes = 0
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._resets = 0
        self._policy_failures = 0
        self._lock = RLock()

    def get(self, key: tuple[object, ...]) -> CachedValue | None:
        """Return a value only when its complete authority key matches."""
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                self._misses += 1
                return None
            self._entries.move_to_end(key)
            self._hits += 1
            return entry[0]

    def store(self, key: tuple[object, ...], value: CachedValue) -> bool:
        """Retain a value only if it fits the deterministic LRU policy."""
        try:
            size = _accounted_size((key, value), self._byte_limit)
        except (RecursionError, TypeError, ValueError):
            with self._lock:
                self._policy_failures += 1
            return False
        if size > self._byte_limit:
            with self._lock:
                self._policy_failures += 1
            return False
        with self._lock:
            previous = self._entries.pop(key, None)
            if previous is not None:
                self._current_bytes -= previous[1]
            while self._entries and (
                len(self._entries) >= self._entry_limit
                or self._current_bytes + size > self._byte_limit
            ):
                _, (_, evicted_size) = self._entries.popitem(last=False)
                self._current_bytes -= evicted_size
                self._evictions += 1
            if self._current_bytes + size > self._byte_limit:
                self._policy_failures += 1
                return False
            self._entries[key] = (value, size)
            self._current_bytes += size
            self._peak_entries = max(self._peak_entries, len(self._entries))
            self._peak_bytes = max(self._peak_bytes, self._current_bytes)
            return True

    def reset(self) -> None:
        """Discard retained process-local output without changing authority state."""
        with self._lock:
            self._entries.clear()
            self._current_bytes = 0
            self._resets += 1

    def metrics(self) -> dict[str, int]:
        """Expose bounded lifecycle counters for isolated profile evidence."""
        with self._lock:
            return {
                "hits": self._hits,
                "misses": self._misses,
                "evictions": self._evictions,
                "resets": self._resets,
                "policy_failures": self._policy_failures,
                "current_entries": len(self._entries),
                "current_bytes": self._current_bytes,
                "peak_entries": self._peak_entries,
                "peak_bytes": self._peak_bytes,
                "entry_limit": self._entry_limit,
                "byte_limit": self._byte_limit,
            }

    def values(self) -> tuple[CachedValue, ...]:
        """Retain the existing profile seam without exposing mutable entries."""
        with self._lock:
            return tuple(value for value, _ in self._entries.values())

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)


def _accounted_size(value: object, limit: int) -> int:
    """Estimate one entry's retained object graph without unbounded traversal."""
    seen: set[int] = set()

    def visit(item: object) -> int:
        identity = id(item)
        if identity in seen:
            return 0
        seen.add(identity)
        size = getsizeof(item)
        if size > limit:
            return size
        if isinstance(item, dict):
            size += sum(visit(key) + visit(value) for key, value in item.items())
        elif isinstance(item, (list, tuple, set, frozenset)):
            size += sum(visit(member) for member in item)
        elif is_dataclass(item) and not isinstance(item, type):
            size += sum(visit(getattr(item, field.name)) for field in fields(item))
        return size

    return visit(value)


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
    model_version: str | None,
    snapshot: MergedEvidenceSnapshot,
    cache: BoundedLearningCache[LearnedQueryVariant],
) -> tuple[LearnedQueryVariant, ...]:
    """Build at most three durable lookup attempts for each eligible provider."""
    variants: list[LearnedQueryVariant] = []
    providers = set(_community_provider_namespaces())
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
                model_version,
                *snapshot.cache_token,
            )
            cached = cache.get(key)
            if cached is not None:
                variants.append(cached)
                continue
            variant = LearnedQueryVariant(provider, title, index, provenance)
            cache.store(key, variant)
            variants.append(variant)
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


def _community_provider_namespaces() -> frozenset[str]:
    """Load catalog provider namespaces only when a live resolver needs them."""
    from .evidence_merge import COMMUNITY_PROVIDER_NAMESPACES

    return frozenset(COMMUNITY_PROVIDER_NAMESPACES)
