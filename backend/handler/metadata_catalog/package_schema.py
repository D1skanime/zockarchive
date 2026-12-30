"""Catalog transport DTOs and portable-value validation rules."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Literal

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
    base_manifest_digest: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    source_manifest_digest: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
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
