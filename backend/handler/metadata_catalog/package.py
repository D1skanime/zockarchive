"""Strict, non-executable metadata catalog package validation.

The importer consumes only a manifest and manifest-named JSONL shards. These
helpers reject malformed or ambiguous JSON before database activation.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Mapping

from handler.metadata_catalog.package_schema import (
    BATCH_SIZE,
    ENTRY_MAX_COUNT,
    LINE_MAX_BYTES,
    MANIFEST_MAX_BYTES,
    MAX_ALIASES,
    MAX_COMMUNITY_EVIDENCE,
    MAX_DEPTH,
    MAX_IDENTIFIERS,
    MAX_RELATIONSHIPS,
    MAX_TEXTS,
    PACKAGE_MAX_BYTES,
    PORTABLE_EVIDENCE_FIELDS,
    SHARD_MAX_BYTES,
    CatalogEntryInput,
    CatalogEvidenceProvenanceInput,
    CatalogIdentifierInput,
    CatalogLearningEvidenceInput,
    CatalogManifest,
    CatalogOriginalContextInput,
    CatalogPackageError,
    CatalogProviderTargetInput,
    CatalogStableIdentityInput,
    CatalogTextInput,
    ShardManifest,
    format_utc_timestamp,
    is_private_filesystem_path,
    parse_utc_timestamp,
)
from handler.metadata_catalog.provider_namespaces import (
    normalize_catalog_provider_namespace,
)

__all__ = [
    "BATCH_SIZE",
    "ENTRY_MAX_COUNT",
    "LINE_MAX_BYTES",
    "MANIFEST_MAX_BYTES",
    "MAX_ALIASES",
    "MAX_COMMUNITY_EVIDENCE",
    "MAX_DEPTH",
    "MAX_IDENTIFIERS",
    "MAX_RELATIONSHIPS",
    "MAX_TEXTS",
    "PACKAGE_MAX_BYTES",
    "PORTABLE_EVIDENCE_FIELDS",
    "SHARD_MAX_BYTES",
    "CatalogEntryInput",
    "CatalogEvidenceProvenanceInput",
    "CatalogIdentifierInput",
    "CatalogLearningEvidenceInput",
    "CatalogManifest",
    "CatalogOriginalContextInput",
    "CatalogPackageError",
    "CatalogProviderTargetInput",
    "CatalogStableIdentityInput",
    "CatalogTextInput",
    "ShardManifest",
    "ValidatedShard",
    "community_evidence_independence_key",
    "format_utc_timestamp",
    "is_private_filesystem_path",
    "legacy_evidence_key",
    "parse_json",
    "parse_utc_timestamp",
    "stable_evidence_key",
    "validate_manifest",
    "validate_package_files",
    "validate_shard",
]


def _no_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CatalogPackageError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json(raw: bytes, *, limit: int) -> Any:
    """Parse bounded JSON while rejecting duplicate keys and deep objects."""
    if len(raw) > limit:
        raise CatalogPackageError("JSON input exceeds byte limit")
    try:
        text = raw.decode("utf-8", errors="strict")
        value = json.loads(text, object_pairs_hook=_no_duplicate_pairs)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CatalogPackageError("invalid UTF-8 JSON") from error
    if _depth(value) > MAX_DEPTH:
        raise CatalogPackageError("JSON exceeds maximum nesting depth")
    return value


def _depth(value: Any) -> int:
    if not isinstance(value, (dict, list)):
        return 0
    values = value.values() if isinstance(value, dict) else value
    return 1 + max((_depth(item) for item in values), default=0)


def stable_evidence_key(
    dataset_namespace: str, evidence: CatalogLearningEvidenceInput
) -> str:
    """Derive the package key from the scan-provider target, not its provenance spelling."""
    return _evidence_key(
        dataset_namespace,
        identity_namespace=evidence.identity.namespace,
        identity_value=evidence.identity.value,
        platform_key=evidence.identity.platform_key,
        provider_namespace=normalize_catalog_provider_namespace(
            evidence.provider.namespace
        ),
        provider_id=evidence.provider.value,
        original_context=evidence.original_context.model_dump(mode="json"),
        provenance_source_namespace=evidence.provenance.source_namespace,
        provenance_source_release=evidence.provenance.source_release,
        revision=evidence.revision,
    )


def community_evidence_independence_key(
    *,
    identity_namespace: str,
    identity_value: str,
    platform_key: str,
    provider_namespace: str,
    provider_id: str,
    original_context: Mapping[str, object],
    provenance_source_namespace: str,
    provenance_source_release: str,
    revision: int,
) -> str:
    """Correlate one upstream observation across independently named packages.

    The package namespace stays in :func:`stable_evidence_key` for release and
    rollback isolation. It must not make a copied upstream observation count
    as a second independent learning example.
    """
    return _evidence_key(
        "community-independence-v1",
        identity_namespace=identity_namespace,
        identity_value=identity_value,
        platform_key=platform_key,
        provider_namespace=normalize_catalog_provider_namespace(provider_namespace),
        provider_id=provider_id,
        original_context=original_context,
        provenance_source_namespace=provenance_source_namespace,
        provenance_source_release=provenance_source_release,
        revision=revision,
    )


def legacy_evidence_key(
    dataset_namespace: str,
    *,
    identity_namespace: str,
    identity_value: str,
    platform_key: str,
    provider_namespace: str,
    provider_id: str,
    original_context: Mapping[str, object],
    provenance_source_namespace: str,
    provenance_source_release: str,
    revision: int,
) -> str:
    """Recreate the pre-normalization schema-2 key for withdrawal compatibility."""
    return _evidence_key(
        dataset_namespace,
        identity_namespace=identity_namespace,
        identity_value=identity_value,
        platform_key=platform_key,
        provider_namespace=provider_namespace,
        provider_id=provider_id,
        original_context=original_context,
        provenance_source_namespace=provenance_source_namespace,
        provenance_source_release=provenance_source_release,
        revision=revision,
    )


def _evidence_key(
    dataset_namespace: str,
    *,
    identity_namespace: str,
    identity_value: str,
    platform_key: str,
    provider_namespace: str,
    provider_id: str,
    original_context: Mapping[str, object],
    provenance_source_namespace: str,
    provenance_source_release: str,
    revision: int,
) -> str:
    """Hash explicitly supplied semantic evidence fields without storing an alias."""
    original_context_json = json.dumps(
        original_context,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    key_material = "\x1f".join(
        (
            dataset_namespace,
            identity_namespace,
            identity_value,
            platform_key,
            provider_namespace,
            provider_id,
            hashlib.sha256(original_context_json.encode("utf-8")).hexdigest(),
            provenance_source_namespace,
            provenance_source_release,
            str(revision),
        )
    )
    return hashlib.sha256(key_material.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ValidatedShard:
    manifest: ShardManifest
    entries: Iterable[CatalogEntryInput]


def validate_manifest(raw: bytes) -> CatalogManifest:
    return CatalogManifest.model_validate(parse_json(raw, limit=MANIFEST_MAX_BYTES))


def validate_shard(manifest: ShardManifest, raw: bytes) -> list[CatalogEntryInput]:
    if len(raw) != manifest.size_bytes:
        raise CatalogPackageError("shard size does not match manifest")
    if hashlib.sha256(raw).hexdigest() != manifest.digest:
        raise CatalogPackageError("shard digest does not match manifest")
    entries: list[CatalogEntryInput] = []
    for line in raw.splitlines():
        if len(line) > LINE_MAX_BYTES:
            raise CatalogPackageError("JSONL line exceeds byte limit")
        if not line.strip():
            raise CatalogPackageError("empty JSONL lines are not allowed")
        entries.append(
            CatalogEntryInput.model_validate(parse_json(line, limit=LINE_MAX_BYTES))
        )
    if len(entries) != manifest.entries:
        raise CatalogPackageError("shard entry count does not match manifest")
    return entries


def validate_package_files(
    manifest_raw: bytes, shard_files: Mapping[str, bytes]
) -> tuple[CatalogManifest, list[CatalogEntryInput]]:
    """Validate the complete finite package before any database staging starts."""
    manifest = validate_manifest(manifest_raw)
    expected_names = {shard.name for shard in manifest.shards}
    if set(shard_files) != expected_names:
        raise CatalogPackageError("package shards do not exactly match the manifest")
    total_size = len(manifest_raw)
    entries: list[CatalogEntryInput] = []
    for shard in manifest.shards:
        raw = shard_files[shard.name]
        total_size += len(raw)
        if total_size > PACKAGE_MAX_BYTES:
            raise CatalogPackageError("package exceeds total byte limit")
        entries.extend(validate_shard(shard, raw))
        if len(entries) > ENTRY_MAX_COUNT:
            raise CatalogPackageError("package contains too many entries")
    if manifest.schema_version == "1" and any(
        entry.learning_evidence for entry in entries
    ):
        raise CatalogPackageError("learning evidence requires catalog schema version 2")
    evidence_keys = [
        stable_evidence_key(manifest.dataset_namespace, evidence)
        for entry in entries
        for evidence in entry.learning_evidence
    ]
    if len(evidence_keys) != len(set(evidence_keys)):
        raise CatalogPackageError("package repeats a community evidence key")
    return manifest, entries
