"""Secret-free evidence contract for isolated Phase 63 image lifecycle runs.

The contract records observed facts only. Missing registry, predecessor, fixture,
or runtime observations are evidence limits, never values that a caller may infer.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from typing import Any

FULL_IMAGE = "ghcr.io/d1skanime/zockarchive:0.1.0-beta.25"
SLIM_IMAGE = "ghcr.io/d1skanime/zockarchive:0.1.0-beta.25-slim"
ALLOWED_IMAGES = frozenset((FULL_IMAGE, SLIM_IMAGE))
ALLOWED_IMAGE_DIGESTS = {
    FULL_IMAGE: "sha256:a6c7147ec03db253c392fbc294598135f5465d4b6014ebe8de32ac57ece2508a",
    SLIM_IMAGE: "sha256:ced4f0784cfa297dee689e42408929d66979ce41292ef1520041ef9181e71135",
}
PRESERVED_FIELDS = ("catalog", "media", "identifiers", "settings", "selections")
SECRET_KEY = re.compile(
    r"(token|password|secret|cookie|credential|authorization)", re.I
)
SECRET_VALUE = re.compile(r"(?i)(bearer\s+|basic\s+|://[^/@\s:]+:)[^\s@]+")
DIGEST = re.compile(r"sha256:[a-f0-9]{64}$")


def redact(value: Any) -> Any:
    """Remove credentials from nested receipt values before serialisation."""
    if isinstance(value, dict):
        return {
            key: "[redacted]" if SECRET_KEY.search(str(key)) else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return SECRET_VALUE.sub(r"\1[redacted]", value)
    return value


def public_receipt_value(value: Any, run_token: str) -> Any:
    """Replace the private run token in every value emitted by a receipt."""
    if isinstance(value, dict):
        return {
            public_receipt_value(key, run_token): public_receipt_value(item, run_token)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [public_receipt_value(item, run_token) for item in value]
    if isinstance(value, tuple):
        return [public_receipt_value(item, run_token) for item in value]
    if isinstance(value, str):
        return value.replace(run_token, "<run-token>")
    return value


@dataclass(frozen=True)
class ImageObservation:
    tag: str
    digest: str
    architecture: str

    @property
    def immutable_reference(self) -> str:
        """Return the runtime reference derived from the observed repository digest."""
        repository, _, _ = self.tag.rpartition(":")
        return repository + "@" + self.digest

    def validate(self, *, target: bool = False) -> None:
        if target and self.tag not in ALLOWED_IMAGES:
            raise ValueError("receipt target is not an exact Beta25 image")
        if not DIGEST.fullmatch(self.digest):
            raise ValueError("receipt image digest must be sha256-pinned")
        if target and self.digest != ALLOWED_IMAGE_DIGESTS[self.tag]:
            raise ValueError(
                "receipt target tag no longer resolves to its reviewed digest"
            )
        if not self.architecture:
            raise ValueError("receipt architecture observation is required")


@dataclass(frozen=True)
class FixtureObservation:
    name: str
    sha256: str
    read_only: bool = True

    def validate(self) -> None:
        if not self.name or not re.fullmatch(r"[a-f0-9]{64}", self.sha256):
            raise ValueError("receipt fixture name and SHA-256 are required")
        if not self.read_only:
            raise ValueError("lifecycle fixture must remain read-only")


@dataclass(frozen=True)
class ResourceIdentity:
    project: str
    network: str
    volumes: tuple[str, ...]

    def validate(self) -> None:
        if not re.fullmatch(r"pgdp34-[a-f0-9]{32}", self.project):
            raise ValueError("receipt must use a generated Phase 34 project identity")
        if self.network != self.project + "_isolated" or not self.volumes:
            raise ValueError("receipt resource identities are incomplete")


@dataclass(frozen=True)
class StateComparison:
    before: dict[str, str]
    after: dict[str, str]

    def validate(self) -> None:
        expected = set(PRESERVED_FIELDS)
        if set(self.before) != expected or set(self.after) != expected:
            raise ValueError("receipt comparison must cover every preservation field")
        if any(not value for value in (*self.before.values(), *self.after.values())):
            raise ValueError("receipt comparison values must be observed")

    @property
    def preserved(self) -> dict[str, bool]:
        return {
            field: self.before[field] == self.after[field] for field in PRESERVED_FIELDS
        }


@dataclass
class LifecycleReceipt:
    target: ImageObservation
    fixture: FixtureObservation | None
    resources: ResourceIdentity | None
    upgrade_source: ImageObservation | None = None
    observations: dict[str, Any] = field(default_factory=dict)
    comparison: StateComparison | None = None
    evidence_limits: list[str] = field(default_factory=list)
    backup_role: str = "data rollback point, not a code rollback claim"

    def limit(self, message: str) -> None:
        if message and message not in self.evidence_limits:
            self.evidence_limits.append(message)

    def record(self, stage: str, observation: Any) -> None:
        if stage not in {
            "setup",
            "login",
            "library",
            "small_download",
            "upgrade",
            "backup",
            "restore",
            "restart_login",
        }:
            raise ValueError("unknown lifecycle stage")
        self.observations[stage] = redact(observation)

    def validate(self) -> None:
        self.target.validate(target=True)
        if self.fixture is None:
            self.limit("fixture observation unavailable")
        else:
            self.fixture.validate()
        if self.resources is None:
            self.limit("generated resource identities unavailable")
        else:
            self.resources.validate()
        if self.upgrade_source is None:
            self.limit("upgrade not run: immutable predecessor unavailable")
        else:
            self.upgrade_source.validate()
        if self.comparison is None:
            self.limit("preservation comparison unavailable")
        else:
            self.comparison.validate()
        if self.backup_role != "data rollback point, not a code rollback claim":
            raise ValueError("receipt must not describe backup as a code rollback")

    def payload(self, *, run_token: str) -> dict[str, Any]:
        if not re.fullmatch(r"[a-f0-9]{32}", run_token):
            raise ValueError("receipt serialisation requires a generated run token")
        self.validate()
        comparison = None
        if self.comparison is not None:
            comparison = {
                **asdict(self.comparison),
                "preserved": self.comparison.preserved,
            }
        payload = public_receipt_value(
            {
                "kind": "za-phase63-lifecycle-receipt-v1",
                "target": {
                    **asdict(self.target),
                    "immutable_reference": self.target.immutable_reference,
                },
                "upgrade_source": (
                    {
                        **asdict(self.upgrade_source),
                        "immutable_reference": self.upgrade_source.immutable_reference,
                    }
                    if self.upgrade_source is not None
                    else None
                ),
                "fixture": asdict(self.fixture) if self.fixture is not None else None,
                "resources": (
                    asdict(self.resources) if self.resources is not None else None
                ),
                "observations": self.observations,
                "comparison": comparison,
                "backup_role": self.backup_role,
                "evidence_limits": sorted(self.evidence_limits),
            },
            run_token,
        )
        return redact(payload)

    def write(self, path: str, *, run_token: str) -> None:
        encoded = (
            json.dumps(self.payload(run_token=run_token), indent=2, sort_keys=True)
            + "\n"
        )
        if run_token in encoded:
            raise ValueError("receipt serialisation leaked the generated run token")
        with open(path, "w", encoding="utf-8") as stream:
            stream.write(encoded)


def fixture_digest(path: str) -> str:
    """Return the SHA-256 used to bind a read-only fixture to a receipt."""
    with open(path, "rb") as stream:
        return sha256(stream.read()).hexdigest()
