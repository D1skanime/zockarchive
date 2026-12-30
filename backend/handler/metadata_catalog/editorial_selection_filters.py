"""Normalize selection filters against the existing editorial list contracts."""

from datetime import UTC, datetime

from handler.metadata.manual_description import normalize_locale
from handler.metadata_catalog.contribution_provider_keys import canonical_provider

_STATUSES = {
    "draft",
    "in_review",
    "approved",
    "revision_requested",
    "rejected",
    "withdrawn",
    "conflicted",
}


def selection_filters(target: str, raw: dict) -> dict:
    filters = dict(raw)
    for key in ("query", "field", "locale", "platform", "provider", "status"):
        value = filters.get(key)
        if isinstance(value, str):
            filters[key] = value or None
    if (
        target != "conflict"
        and filters.get("status")
        and filters["status"] not in _STATUSES
    ):
        raise ValueError("invalid_selection_status")
    if target == "contribution" and filters.get("provider"):
        provider = canonical_provider(filters["provider"])
        if provider is None:
            raise ValueError("invalid_selection_provider")
        filters["provider"] = provider
    if target == "catalog":
        if filters.get("field"):
            raise ValueError("invalid_selection_filter")
        if filters.get("platform_missing") and filters.get("platform") is not None:
            raise ValueError("invalid_selection_filter")
        if (filters.get("locale") is None) != (filters.get("missing") is None):
            raise ValueError("invalid_selection_filter")
        if filters.get("locale"):
            filters["locale"] = normalize_locale(filters["locale"])
    elif target == "contribution":
        if filters.get("platform_missing") or filters.get("missing") is not None:
            raise ValueError("invalid_selection_filter")
    elif target == "conflict":
        if (
            filters.get("query")
            or filters.get("field")
            or filters.get("locale")
            or filters.get("missing") is not None
        ):
            raise ValueError("invalid_selection_filter")
        if filters.get("platform_missing") and filters.get("platform") is not None:
            raise ValueError("invalid_selection_filter")
        if filters.get("kind") not in {
            None,
            "evidence",
            "description",
            "provider_collision",
            "identity_multiplicity",
        }:
            raise ValueError("invalid_selection_filter")
        if filters.get("status") not in {
            None,
            "unknown",
            "unreviewed",
            "confirmed",
            "not_conflict",
            "conflicted",
        }:
            raise ValueError("invalid_selection_filter")
        if filters.get("risk") not in {None, "potential", "unknown"}:
            raise ValueError("invalid_selection_filter")
        if filters.get("provider"):
            provider = canonical_provider(filters["provider"])
            if provider is None:
                raise ValueError("invalid_selection_provider")
            filters["provider"] = provider
        for key in ("since", "until"):
            if filters.get(key):
                try:
                    date = datetime.fromisoformat(filters[key])
                    if date.utcoffset() is None:
                        raise ValueError("timezone_required")
                    filters[key] = date.astimezone(UTC).isoformat()
                except (TypeError, ValueError) as error:
                    raise ValueError("invalid_selection_filter") from error
        if (
            filters.get("since")
            and filters.get("until")
            and filters["since"] >= filters["until"]
        ):
            raise ValueError("invalid_selection_filter")
        filters["sort"] = filters.get("sort") or "newest"
    else:
        raise ValueError("invalid_selection_target")
    if target != "conflict" and any(
        filters.get(key) for key in ("kind", "since", "until", "sort", "risk")
    ):
        raise ValueError("invalid_selection_filter")
    return filters
