"""Strict, non-executable metadata catalog package validation.

The importer consumes only a manifest and manifest-named JSONL shards.  These
helpers reject malformed or ambiguous JSON before database activation.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Any, Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from handler.metadata.manual_description import DESCRIPTION_MAX_LENGTH, normalize_locale
from handler.metadata_catalog.provider_namespaces import (
    normalize_catalog_provider_namespace,
)

MANIFEST_MAX_BYTES = 1 * 1024 * 1024
SHARD_MAX_BYTES = 64 * 1024 * 1024
LINE_MAX_BYTES = 2 * 1024 * 1024
PACKAGE_MAX_BYTES = 1 * 1024 * 1024 * 1024
ENTRY_MAX_COUNT = 200_000
MAX_DEPTH = 16
MAX_TEXTS = 32
MAX_ALIASES = 64
MAX_IDENTIFIERS = 64
MAX_RELATIONSHIPS = 64
MAX_COMMUNITY_EVIDENCE = 64
BATCH_SIZE = 250
PORTABLE_EVIDENCE_FIELDS = frozenset(
    {
        "identity",
        "provider",
        "original_context",
        "aliases",
        "provenance",
        "revision",
        "valid_from",
        "valid_until",
        "state",
        "retracted_evidence_key",
        "conflict_reason",
    }
)
PRIVATE_FILESYSTEM_PATH = re.compile(
    r"^(?:/|[A-Za-z]:[\\\\/]|\\\\|file:)", re.IGNORECASE
)
UTC_TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


class CatalogPackageError(ValueError):
    """A package violates the catalog contract and must remain inactive."""


def is_private_filesystem_path(value: str) -> bool:
    """Identify absolute host path shapes that cannot travel in community evidence.

    Drive letters are only paths when followed by a Windows separator, so a
    portable title such as ``C: The Game`` remains valid.
    """
    return bool(PRIVATE_FILESYSTEM_PATH.match(value.strip()))


def parse_utc_timestamp(value: str) -> datetime:
    """Parse the one portable validity format, always as an aware UTC instant."""
    try:
        return datetime.strptime(value, UTC_TIMESTAMP_FORMAT).replace(tzinfo=UTC)
    except ValueError as error:
        raise ValueError(
            "timestamps must use UTC RFC3339 seconds ending in Z"
        ) from error


def format_utc_timestamp(value: datetime) -> str:
    """Serialize an aware UTC instant in the catalog's canonical validity format."""
    return value.astimezone(UTC).strftime(UTC_TIMESTAMP_FORMAT)


def _no_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CatalogPackageError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json(raw: bytes, *, limit: int) -> Any:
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


class ShardManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    size_bytes: int = Field(ge=0, le=SHARD_MAX_BYTES)
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    entries: int = Field(ge=0, le=ENTRY_MAX_COUNT)

    @field_validator("name")
    @classmethod
    def safe_name(cls, value: str) -> str:
        path = PurePosixPath(value)
        if path.name != value or value in {".", ".."} or "\\" in value:
            raise ValueError("shard name must be a plain relative filename")
        return value


class CatalogManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_namespace: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{0,119}$")
    schema_version: str = Field(min_length=1, max_length=32)
    release_id: str = Field(min_length=1, max_length=120)
    release_sequence: int = Field(ge=0)
    mode: str = Field(pattern=r"^(snapshot|delta)$")
    min_app_version: str = Field(min_length=1, max_length=40)
    max_app_version: str = Field(min_length=1, max_length=40)
    shards: list[ShardManifest] = Field(min_length=1, max_length=1000)
    license: dict[str, str] = Field(default_factory=dict)
    publisher: dict[str, str] = Field(default_factory=dict)

    @field_validator("shards")
    @classmethod
    def unique_shards(cls, value: list[ShardManifest]) -> list[ShardManifest]:
        if len({shard.name for shard in value}) != len(value):
            raise ValueError("shard names must be unique")
        if sum(shard.entries for shard in value) > ENTRY_MAX_COUNT:
            raise ValueError("package contains too many entries")
        if sum(shard.size_bytes for shard in value) > PACKAGE_MAX_BYTES:
            raise ValueError("package exceeds size limit")
        return value

    @field_validator("schema_version")
    @classmethod
    def supported_schema_version(cls, value: str) -> str:
        if value not in {"1", "2"}:
            raise ValueError("unsupported catalog schema version")
        return value


class CatalogIdentifierInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=255)
    platform_key: str | None = Field(default=None, max_length=120)
    context: str = Field(default="", max_length=255)


class CatalogTextInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    locale: str
    value: str = Field(min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
    provenance: dict[str, str] = Field(default_factory=dict)

    @field_validator("locale")
    @classmethod
    def locale_is_normalized(cls, value: str) -> str:
        return normalize_locale(value)


class CatalogStableIdentityInput(BaseModel):
    """Portable game identity, never an installation-local database reference."""

    model_config = ConfigDict(extra="forbid")

    namespace: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{0,119}$")
    value: str = Field(min_length=1, max_length=255)
    platform_key: str = Field(min_length=1, max_length=120)


class CatalogProviderTargetInput(BaseModel):
    """A provider-native target reference without payload or media bytes."""

    model_config = ConfigDict(extra="forbid")

    namespace: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{0,119}$")
    value: str = Field(min_length=1, max_length=255)

    @field_validator("namespace")
    @classmethod
    def namespace_has_search_consumer(cls, value: str) -> str:
        normalize_catalog_provider_namespace(value)
        return value


class CatalogOriginalContextInput(BaseModel):
    """Bounded original naming signals used only to derive search suggestions."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=700)
    region: str | None = Field(default=None, max_length=120)
    language: str | None = Field(default=None, max_length=35)
    serial: str | None = Field(default=None, max_length=120)
    edition: str | None = Field(default=None, max_length=120)
    sequel: str | None = Field(default=None, max_length=120)


class CatalogEvidenceProvenanceInput(BaseModel):
    """Reviewable release provenance, deliberately excluding accounts and paths."""

    model_config = ConfigDict(extra="forbid")

    source_namespace: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{0,119}$")
    source_release: str = Field(min_length=1, max_length=120)
    review_reference: str = Field(min_length=1, max_length=160)


class CatalogLearningEvidenceInput(BaseModel):
    """A declarative community suggestion, never a learned model or confirmation."""

    model_config = ConfigDict(extra="forbid")

    identity: CatalogStableIdentityInput
    provider: CatalogProviderTargetInput
    original_context: CatalogOriginalContextInput
    aliases: list[str] = Field(default_factory=list, max_length=MAX_ALIASES)
    provenance: CatalogEvidenceProvenanceInput
    revision: int = Field(ge=0)
    valid_from: str | None = Field(default=None, max_length=40)
    valid_until: str | None = Field(default=None, max_length=40)
    state: Literal["active", "tombstoned", "conflicted"] = "active"
    retracted_evidence_key: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    conflict_reason: str | None = Field(default=None, max_length=400)

    @field_validator("valid_from", "valid_until")
    @classmethod
    def validity_timestamp_is_canonical(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return format_utc_timestamp(parse_utc_timestamp(value))

    @field_validator("aliases")
    @classmethod
    def aliases_are_bounded(cls, value: list[str]) -> list[str]:
        if any(not alias or len(alias) > 700 for alias in value):
            raise ValueError("evidence aliases must be non-empty bounded strings")
        if len(set(value)) != len(value):
            raise ValueError("evidence aliases must be unique")
        return value

    @model_validator(mode="after")
    def excludes_private_filesystem_paths(self) -> "CatalogLearningEvidenceInput":
        """Reject machine-specific paths before package staging or export."""
        portable_values = (
            self.identity.namespace,
            self.identity.value,
            self.identity.platform_key,
            self.provider.namespace,
            self.provider.value,
            *(
                value
                for value in self.original_context.model_dump().values()
                if isinstance(value, str)
            ),
            *self.aliases,
            *self.provenance.model_dump().values(),
            *(value for value in (self.valid_from, self.valid_until) if value),
            *(value for value in (self.conflict_reason,) if value),
        )
        if any(is_private_filesystem_path(value) for value in portable_values):
            raise ValueError(
                "learning evidence cannot contain a private filesystem path"
            )
        return self

    @model_validator(mode="after")
    def retraction_matches_state(self) -> "CatalogLearningEvidenceInput":
        if self.retracted_evidence_key and self.state != "tombstoned":
            raise ValueError(
                "only tombstoned evidence can retract another evidence key"
            )
        return self

    @model_validator(mode="after")
    def validity_window_is_ordered(self) -> "CatalogLearningEvidenceInput":
        if self.valid_from and self.valid_until and self.valid_from > self.valid_until:
            raise ValueError("valid_from must not be after valid_until")
        return self


class CatalogEntryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    catalog_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    revision: int = Field(ge=0)
    kind: str = Field(min_length=1, max_length=32)
    title: str = Field(min_length=1, max_length=700)
    platform_key: str | None = Field(default=None, max_length=120)
    aliases: list[str] = Field(default_factory=list, max_length=MAX_ALIASES)
    identifiers: list[CatalogIdentifierInput] = Field(
        default_factory=list, max_length=MAX_IDENTIFIERS
    )
    texts: dict[str, list[CatalogTextInput]] = Field(
        default_factory=dict, max_length=MAX_TEXTS
    )
    relationships: list[dict[str, str]] = Field(
        default_factory=list, max_length=MAX_RELATIONSHIPS
    )
    fields: dict[str, str | int | bool | None] = Field(default_factory=dict)
    learning_evidence: list[CatalogLearningEvidenceInput] = Field(
        default_factory=list, max_length=MAX_COMMUNITY_EVIDENCE
    )
    tombstone: bool = False

    @field_validator("relationships")
    @classmethod
    def relationships_are_typed(
        cls, value: list[dict[str, str]]
    ) -> list[dict[str, str]]:
        for relationship in value:
            if set(relationship) != {"catalog_id", "relation"}:
                raise ValueError("relationships must contain catalog_id and relation")
            if not relationship["catalog_id"] or not relationship["relation"]:
                raise ValueError("relationships cannot be empty")
        return value

    @field_validator("texts")
    @classmethod
    def text_count_is_bounded(
        cls, value: dict[str, list[CatalogTextInput]]
    ) -> dict[str, list[CatalogTextInput]]:
        if sum(len(texts) for texts in value.values()) > MAX_TEXTS:
            raise ValueError("entry contains too many localized texts")
        for field, texts in value.items():
            if not field or len({text.locale for text in texts}) != len(texts):
                raise ValueError("localized text fields need unique non-empty locales")
        return value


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
    """Recreate the pre-normalization schema-2 key for withdrawal compatibility.

    The returned hash is only an alias for matching a stored withdrawal. New
    evidence keys must use :func:`stable_evidence_key`.
    """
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
