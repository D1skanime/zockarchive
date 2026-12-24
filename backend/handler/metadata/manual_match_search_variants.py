"""Bounded aliases for a deliberate, provider-backed manual title search."""

from __future__ import annotations

import asyncio
import re
import unicodedata
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

MAX_FALLBACK_VARIANTS = 3
_ARTICLE_PREFIX = re.compile(r"^(?:the|an?|le|la|les)\s+", re.IGNORECASE)
_ARTICLE_SUFFIX = re.compile(r"^(.*?),\s*(the|an?)$", re.IGNORECASE)
_TITLE_SEPARATOR = re.compile(r"\s*[:\-–—]\s*")
_TITLE_TOKEN = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True, slots=True)
class ProviderSearchOutcome:
    """Provider results plus IDs fetched through a safe fallback title."""

    candidates: list[dict[str, Any]]
    fallback_ids: frozenset[str]


def search_title_variants(title: str, aliases: tuple[str, ...] = ()) -> tuple[str, ...]:
    """Return a small title-preserving fallback sequence for manual searches.

    We intentionally do not remove numbers, edition markers, or arbitrary
    tokens. A suffix after a title separator is useful only as a final lookup
    fallback for providers whose index omits the franchise prefix.
    """

    canonical = " ".join(title.split())
    if not canonical:
        return ()

    source_titles = [canonical, *(" ".join(alias.split()) for alias in aliases)]
    variants = [source_title for source_title in source_titles if source_title]
    for source_title in source_titles:
        variants.extend(_variants_for_title(source_title)[1:])

    unique: list[str] = []
    seen: set[str] = set()
    for variant in variants:
        key = unicodedata.normalize("NFC", variant).casefold()
        if key and key not in seen:
            unique.append(variant)
            seen.add(key)
    return tuple(unique[: MAX_FALLBACK_VARIANTS + 1])


def _variants_for_title(title: str) -> list[str]:
    canonical = " ".join(title.split())
    if not canonical:
        return []
    variants = [canonical]
    suffix_match = _ARTICLE_SUFFIX.match(canonical)
    if suffix_match:
        variants.append(f"{suffix_match.group(2)} {suffix_match.group(1)}")
    else:
        without_article = _ARTICLE_PREFIX.sub("", canonical)
        if without_article != canonical:
            variants.append(without_article)
    punctuation = (
        canonical.replace("’", "'")
        .replace("‘", "'")
        .replace("–", "-")
        .replace("—", "-")
    )
    if punctuation != canonical:
        variants.append(punctuation)
    title_parts = _TITLE_SEPARATOR.split(canonical, maxsplit=1)
    if len(title_parts) == 2 and len(_title_tokens(title_parts[1])) >= 2:
        variants.append(title_parts[1].strip())
    return variants


async def search_missing_provider_variants(
    title: str,
    lookups: Mapping[str, Callable[[str], Awaitable[list[dict[str, Any]]]]],
    id_keys: Mapping[str, str],
    fallback_enabled: Mapping[str, bool],
    aliases: tuple[str, ...] = (),
) -> tuple[dict[str, ProviderSearchOutcome], tuple[str, ...]]:
    """Search each provider once, then only retry empty providers sequentially.

    A provider exception is not retried with aliases. This preserves a genuine
    provider failure for the caller instead of making it look like no result.
    """

    initial = await asyncio.gather(
        *(lookup(title) for lookup in lookups.values()), return_exceptions=True
    )
    outcomes: dict[str, ProviderSearchOutcome] = {}
    failures: list[str] = []
    variants = search_title_variants(title, aliases)[1:]
    for (provider, lookup), result in zip(lookups.items(), initial, strict=True):
        id_key = id_keys[provider]
        if isinstance(result, BaseException):
            failures.append(provider)
            outcomes[provider] = ProviderSearchOutcome([], frozenset())
            continue
        candidates = _unique_by_provider_id(result, id_key)
        fallback_ids: set[str] = set()
        if not candidates and fallback_enabled.get(provider, False):
            for variant in variants:
                try:
                    fallback = await lookup(variant)
                except Exception:
                    failures.append(provider)
                    break
                candidates = _matching_variant_candidates(fallback, variant, id_key)
                if candidates:
                    fallback_ids = {str(candidate[id_key]) for candidate in candidates}
                    break
        outcomes[provider] = ProviderSearchOutcome(candidates, frozenset(fallback_ids))
    return outcomes, tuple(dict.fromkeys(failures))


def _matching_variant_candidates(
    candidates: list[dict[str, Any]], variant: str, id_key: str
) -> list[dict[str, Any]]:
    return [
        candidate
        for candidate in _unique_by_provider_id(candidates, id_key)
        if _title_matches_variant(str(candidate.get("name") or ""), variant)
    ]


def _unique_by_provider_id(
    candidates: list[dict[str, Any]], id_key: str
) -> list[dict[str, Any]]:
    unique: list[dict[str, Any]] = []
    seen: set[str] = set()
    for candidate in candidates:
        provider_id = candidate.get(id_key)
        if provider_id in (None, ""):
            continue
        key = str(provider_id)
        if key not in seen:
            unique.append(candidate)
            seen.add(key)
    return unique


def _title_matches_variant(candidate: str, variant: str) -> bool:
    candidate_tokens = _title_tokens(candidate)
    variant_tokens = _title_tokens(variant)
    return bool(variant_tokens) and (
        candidate_tokens == variant_tokens
        or candidate_tokens[-len(variant_tokens) :] == variant_tokens
    )


def _title_tokens(value: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    plain = "".join(char for char in normalized if not unicodedata.combining(char))
    return _TITLE_TOKEN.findall(plain)
