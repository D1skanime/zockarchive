"""Shared catalog-aware value and localized-description resolution rules."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from handler.metadata.manual_description import normalize_description, normalize_locale


@dataclass(frozen=True)
class ResolvedDescription:
    text: str | None
    requested_locale: str
    resolved_locale: str | None
    source: str
    catalog_revision: int | None


def resolve_value(
    *,
    local_is_explicit: bool,
    local_value: object | None,
    catalog_value: object | None,
    provider_value: object | None,
    derived_value: object | None = None,
) -> object | None:
    """Resolve a scalar without using absence as an implicit deletion."""
    if local_is_explicit:
        return local_value
    for candidate in (catalog_value, provider_value, derived_value):
        if candidate is not None:
            return candidate
    return None


def resolve_description(
    *,
    requested_locale: str,
    local_texts: Mapping[str, str] | None,
    catalog_texts: Mapping[str, str] | None,
    provider_texts: Mapping[str, str] | None,
    catalog_revision: int | None,
) -> ResolvedDescription:
    """Resolve exact/base locale before the explicit English source fallback."""
    requested = normalize_locale(requested_locale)
    base = requested.split("-", 1)[0]
    local = _normalized(local_texts)
    catalog = _normalized(catalog_texts)
    provider = _normalized(provider_texts)
    for source, values in (
        ("manual", local),
        ("catalog", catalog),
        ("provider", provider),
    ):
        for locale in _requested_locales(requested, base):
            if locale in values:
                return ResolvedDescription(
                    values[locale],
                    requested,
                    locale,
                    source,
                    catalog_revision if source == "catalog" else None,
                )
    for source, values in (
        ("manual", local),
        ("catalog", catalog),
        ("provider", provider),
    ):
        for locale in ("en", "en-US", "en-GB"):
            if locale in values:
                return ResolvedDescription(
                    values[locale],
                    requested,
                    locale,
                    source,
                    catalog_revision if source == "catalog" else None,
                )
    return ResolvedDescription(None, requested, None, "none", None)


def _requested_locales(requested: str, base: str) -> tuple[str, ...]:
    return (requested,) if requested == base else (requested, base)


def _normalized(values: Mapping[str, str] | None) -> dict[str, str]:
    normalized: dict[str, str] = {}
    for locale, text in (values or {}).items():
        try:
            value = normalize_description(text)
            if value is not None:
                normalized[normalize_locale(locale)] = value
        except (TypeError, ValueError):
            continue
    return normalized
