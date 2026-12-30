"""Portable, context-free fields for the community evidence editor index."""

import hashlib
import json
import re

from handler.metadata_catalog.community_retractions import (
    community_evidence_independence_key_for,
)
from handler.metadata_catalog.contribution_provider_keys import canonical_provider
from handler.metadata_catalog.package import is_private_filesystem_path
from handler.metadata_catalog.package_schema import (
    format_utc_timestamp,
    parse_utc_timestamp,
)
from handler.metadata_catalog.provider_namespaces import (
    normalize_catalog_provider_namespace,
)

_NAMESPACE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,119}$")
_EVIDENCE_KEY = re.compile(r"^[a-f0-9]{64}$")
_RELEASE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")


def _safe(value, maximum: int) -> str | None:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > maximum
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
        or is_private_filesystem_path(value)
    ):
        return None
    return value


def safe_release(value) -> str | None:
    release = _safe(value, 120)
    return release if release is not None and _RELEASE.fullmatch(release) else None


def project_evidence(evidence, identity) -> dict:
    provenance = evidence.provenance if isinstance(evidence.provenance, dict) else {}
    context = (
        evidence.original_context if isinstance(evidence.original_context, dict) else {}
    )
    source = _safe(provenance.get("source_namespace"), 120)
    if source is not None and not _NAMESPACE.fullmatch(source):
        source = None
    release = safe_release(provenance.get("source_release"))
    validity_unknown = False
    valid_from = valid_until = None
    try:
        if evidence.valid_from is not None:
            valid_from = format_utc_timestamp(parse_utc_timestamp(evidence.valid_from))
        if evidence.valid_until is not None:
            valid_until = format_utc_timestamp(
                parse_utc_timestamp(evidence.valid_until)
            )
        if valid_from and valid_until and valid_from > valid_until:
            validity_unknown = True
    except (TypeError, ValueError):
        validity_unknown = True
    independence = None
    if source is not None and release is not None:
        try:
            independence = community_evidence_independence_key_for(evidence, identity)
        except (KeyError, TypeError, ValueError):
            pass
    provider = canonical_provider(evidence.provider_namespace) or "unknown"
    try:
        normalize_catalog_provider_namespace(provider)
        cat_provider = _safe(evidence.provider_id, 255) is not None
    except ValueError:
        cat_provider = False
    aliases = evidence.aliases if isinstance(evidence.aliases, list) else []
    cat_alias = any(_safe(alias, 700) is not None for alias in aliases)
    cat_region = _safe(context.get("region"), 120) is not None
    cat_edition = _safe(context.get("edition"), 120) is not None
    cat_unknown = (
        not cat_provider
        or not isinstance(evidence.aliases, list)
        or not isinstance(evidence.original_context, dict)
        or any(_safe(alias, 700) is None for alias in aliases)
        or (context.get("region") is not None and not cat_region)
        or (context.get("edition") is not None and not cat_edition)
    )
    group = hashlib.sha256(
        json.dumps(
            [identity.catalog_id, evidence.platform_key, provider],
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    return {
        "id": evidence.id,
        "generation_id": evidence.generation_id,
        "group_key": group,
        "catalog_id": identity.catalog_id,
        "platform": evidence.platform_key,
        "provider": provider,
        "evidence_state": evidence.state.value,
        "cat_provider": cat_provider,
        "cat_alias": cat_alias,
        "cat_region": cat_region,
        "cat_edition": cat_edition,
        "cat_unknown": cat_unknown,
        "valid_from": valid_from,
        "valid_until": valid_until,
        "validity_unknown": validity_unknown,
        "retracted_evidence_key": (
            evidence.retracted_evidence_key
            if isinstance(evidence.retracted_evidence_key, str)
            and _EVIDENCE_KEY.fullmatch(evidence.retracted_evidence_key)
            else None
        ),
        "source_namespace": source,
        "source_release": release,
        "review_reference_known": _safe(provenance.get("review_reference"), 160)
        is not None,
        "language": _safe(context.get("language"), 35),
        "region": _safe(context.get("region"), 120),
        "independence_key": independence,
    }
