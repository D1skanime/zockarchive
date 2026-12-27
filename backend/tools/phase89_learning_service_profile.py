"""Profile the existing learning read path only against an isolated harness.

The tool deliberately has no default target. It validates a reviewed fixture
and an explicit harness configuration before importing application modules that
could connect to MariaDB or Valkey. It neither provisions nor tears down
services, calls metadata providers, reads ROM files, or writes durable data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform as host_platform
import re
import resource
import subprocess  # nosec B404 - validates only the requested local Git checkout
import sys
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path
from time import perf_counter_ns
from types import SimpleNamespace
from typing import Any, Callable, Generic, TypeVar, cast

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tools" / "phase89_learning_service_profile_fixture.json"
ISOLATION_MARKER = "phase89-isolated-service-profile"
CONFIGURATION_ENVIRONMENT = (
    "DATABASE_URL",
    "SQLALCHEMY_DATABASE_URI",
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWD",
    "DB_QUERY_JSON",
    "ROMM_DB_DRIVER",
    "REDIS_URL",
    "REDIS_HOST",
    "REDIS_PORT",
    "REDIS_PASSWORD",
    "REDIS_USERNAME",
    "REDIS_DB",
    "REDIS_SSL",
)
FINGERPRINT_LITERAL = re.compile(r"'(?:''|[^'])*'|\b\d+(?:\.\d+)?\b")
FINGERPRINT_SPACE = re.compile(r"\s+")


@dataclass(frozen=True)
class HarnessConfiguration:
    """Resolved ephemeral targets after all target-boundary checks succeed."""

    database: dict[str, Any]
    cache: dict[str, Any]
    harness_id: str


@dataclass(frozen=True)
class SourceCheckout:
    """A revision-checked resolver tree imported by this supplied profiler."""

    root: Path
    revision: str


CachedValue = TypeVar("CachedValue")


class CompatibilityTelemetryCache(Generic[CachedValue]):
    """Instrument the legacy plain-dict resolver caches without changing its tree.

    Immutable main has no cache telemetry contract. This adapter replaces only
    its process-local dictionaries for the profile process and applies the
    later reviewed bounds, so the before report is explicitly compatibility
    telemetry rather than native cache instrumentation.
    """

    def __init__(self, *, entry_limit: int, byte_limit: int) -> None:
        self._entries: OrderedDict[tuple[object, ...], tuple[CachedValue, int]] = (
            OrderedDict()
        )
        self._entry_limit = entry_limit
        self._byte_limit = byte_limit
        self._current_bytes = 0
        self._peak_entries = 0
        self._peak_bytes = 0
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._resets = 0
        self._policy_failures = 0

    def get(self, key: tuple[object, ...]) -> CachedValue | None:
        entry = self._entries.get(key)
        if entry is None:
            self._misses += 1
            return None
        self._entries.move_to_end(key)
        self._hits += 1
        return entry[0]

    def setdefault(
        self, key: tuple[object, ...], default: CachedValue | None = None
    ) -> CachedValue | None:
        entry = self._entries.get(key)
        if entry is not None:
            self._entries.move_to_end(key)
            self._hits += 1
            return entry[0]
        self._misses += 1
        self[key] = cast(CachedValue, default)
        return default

    def __setitem__(self, key: tuple[object, ...], value: CachedValue) -> None:
        try:
            size = accounted_size((key, value), self._byte_limit)
        except (RecursionError, TypeError, ValueError):
            self._policy_failures += 1
            return
        if size > self._byte_limit:
            self._policy_failures += 1
            return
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
            return
        self._entries[key] = (value, size)
        self._current_bytes += size
        self._peak_entries = max(self._peak_entries, len(self._entries))
        self._peak_bytes = max(self._peak_bytes, self._current_bytes)

    def __len__(self) -> int:
        return len(self._entries)

    def values(self) -> tuple[CachedValue, ...]:
        return tuple(value for value, _ in self._entries.values())

    def clear(self) -> None:
        self._entries.clear()
        self._current_bytes = 0
        self._resets += 1

    def metrics(self) -> dict[str, int]:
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


def refuse(reason: str) -> None:
    """Reject an input before it can select a configured application service."""
    raise ValueError(f"Phase89 isolated profile refused: {reason}")


def accounted_size(value: object, limit: int) -> int:
    """Bound recursive accounting for the compatibility cache adapter."""
    seen: set[int] = set()

    def visit(item: object) -> int:
        identity = id(item)
        if identity in seen:
            return 0
        seen.add(identity)
        size = sys.getsizeof(item)
        if size > limit:
            return size
        if isinstance(item, dict):
            size += sum(visit(key) + visit(member) for key, member in item.items())
        elif isinstance(item, (list, tuple, set, frozenset)):
            size += sum(visit(member) for member in item)
        elif is_dataclass(item) and not isinstance(item, type):
            size += sum(visit(getattr(item, field.name)) for field in fields(item))
        return size

    return visit(value)


def load_source_checkout(path: Path, requested_revision: str) -> SourceCheckout:
    """Resolve a detached source tree before its application modules are importable."""
    root = path.resolve()
    if not (root / "backend" / "handler").is_dir():
        refuse("--source-checkout must contain backend/handler")
    try:
        resolved = (
            subprocess.run(  # nosec B603 B607 - fixed executable and argument list
                [
                    "git",
                    "-C",
                    str(root),
                    "rev-parse",
                    "--verify",
                    f"{requested_revision}^{{commit}}",
                ],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        )
        checked_out = (
            subprocess.run(  # nosec B603 B607 - fixed executable and argument list
                ["git", "-C", str(root), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("source checkout revision cannot be validated") from exc
    if resolved != checked_out:
        refuse("--source-checkout HEAD does not match --source-revision")
    return SourceCheckout(root=root, revision=resolved)


def import_source_modules(source: SourceCheckout) -> None:
    """Import only the validated resolver tree, never the profiler's branch tree."""
    source_backend = str(source.root / "backend")
    for name in tuple(sys.modules):
        if name == "handler" or name.startswith("handler."):
            del sys.modules[name]
    sys.path.insert(0, source_backend)


def configure_resolver_cache_telemetry(
    resolver: Any,
) -> tuple[str, Callable[[], dict[str, dict[str, int]]]]:
    """Use native metrics or add bounded profile-only telemetry to old dict caches."""
    metrics = getattr(resolver, "cache_metrics", None)
    if callable(metrics):
        return "native_bounded_cache", metrics
    entry_limit = 100_000
    byte_limit = 128 * 1024 * 1024
    resolver._cache = CompatibilityTelemetryCache[object](
        entry_limit=entry_limit, byte_limit=byte_limit
    )
    resolver._variant_cache = CompatibilityTelemetryCache[object](
        entry_limit=entry_limit, byte_limit=byte_limit
    )
    return (
        "main_compatibility_adapter",
        lambda: {
            "decisions": resolver._cache.metrics(),
            "query_variants": resolver._variant_cache.metrics(),
        },
    )


def disposable_output_directory(raw: str) -> Path:
    """Keep reports below an explicitly supplied disposable TMPDIR root."""
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        refuse("TMPDIR must name a disposable output root")
    assert isinstance(tmpdir, str)
    root = Path(tmpdir).resolve()
    destination = Path(raw).resolve()
    if not root.is_dir() or (destination != root and root not in destination.parents):
        refuse("--output-dir must be below an existing TMPDIR")
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def load_fixture(path: Path) -> dict[str, Any]:
    """Accept only the reviewed two-scale fixture and bounded report contract."""
    try:
        fixture = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("fixture is unreadable JSON") from exc
    required = {
        "profile_version",
        "fixture_kind",
        "provider_mode",
        "scales",
        "limits",
        "required_report_fields",
        "isolation",
    }
    if not isinstance(fixture, dict) or not required <= fixture.keys():
        refuse("fixture lacks required profile fields")
    if (
        fixture["profile_version"] != 1
        or fixture["provider_mode"] != "frozen_local_only"
    ):
        refuse("fixture version or provider mode is not approved")
    if set(fixture["scales"]) != {"100k", "500k"}:
        refuse("fixture must define exactly 100k and 500k profiles")
    required_scale = {
        "game_count",
        "localized_description_count",
        "active_confirmations",
        "retractions",
        "contradictory_evidence",
        "community_generations",
        "history_events",
        "long_history_events_per_context",
        "token_fan_out",
        "concurrent_scan_workers",
        "scan_decisions_per_worker",
        "ui_read_samples",
        "ui_read_parallelism",
    }
    for name, scale in fixture["scales"].items():
        if not isinstance(scale, dict) or not required_scale <= scale.keys():
            refuse(f"{name} profile is incomplete")
        if any(
            not isinstance(scale[key], int) or scale[key] <= 0 for key in required_scale
        ):
            refuse(f"{name} profile has an invalid bounded value")
    limits = fixture["limits"]
    if not isinstance(limits, dict) or any(
        not isinstance(value, int) or value <= 0 for value in limits.values()
    ):
        refuse("fixture limits must be positive integers")
    isolation = fixture["isolation"]
    if (
        not isinstance(isolation, dict)
        or isolation.get("required_marker") != ISOLATION_MARKER
        or not isinstance(isolation.get("schema_prefix"), str)
        or not isinstance(isolation.get("cache_namespace_prefix"), str)
    ):
        refuse("fixture isolation contract is invalid")
    return fixture


def load_harness(path: Path, fixture: dict[str, Any]) -> HarnessConfiguration:
    """Verify explicit ephemeral targets without recording credentials in reports."""
    if any(os.environ.get(name) for name in CONFIGURATION_ENVIRONMENT):
        refuse("inherited database or cache configuration is not allowed")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("service configuration is unreadable JSON") from exc
    if not isinstance(raw, dict) or raw.get("isolation_marker") != ISOLATION_MARKER:
        refuse("missing explicit isolated-service marker")
    if raw.get("frozen_local_provider") is not True:
        refuse("frozen local provider seam is not confirmed")
    harness_id = raw.get("harness_id")
    database, cache = raw.get("database"), raw.get("cache")
    if not isinstance(harness_id, str) or not re.fullmatch(
        r"[a-f0-9]{16,64}", harness_id
    ):
        refuse("harness_id must be a hexadecimal ephemeral identity")
    if not isinstance(database, dict) or not isinstance(cache, dict):
        refuse("database and cache configuration are required")
    required_database = {"driver", "host", "port", "name", "user", "password_env"}
    required_cache = {"host", "port", "database", "namespace", "password_env"}
    if not required_database <= database.keys() or not required_cache <= cache.keys():
        refuse("service configuration is incomplete")
    if database["driver"] not in {"mariadb", "mysql"}:
        refuse("only an isolated MariaDB/MySQL harness is supported")
    if not isinstance(database["port"], int) or not 1 <= database["port"] <= 65535:
        refuse("database port is invalid")
    if not isinstance(cache["port"], int) or not 1 <= cache["port"] <= 65535:
        refuse("cache port is invalid")
    if not isinstance(cache["database"], int) or not 0 <= cache["database"] <= 15:
        refuse("cache database index is invalid")
    isolation = fixture["isolation"]
    if not database["name"].startswith(isolation["schema_prefix"]):
        refuse("database schema does not use the disposable prefix")
    if not cache["namespace"].startswith(isolation["cache_namespace_prefix"]):
        refuse("cache namespace does not use the disposable prefix")
    expected_hosts = (f"sql-phase89-{harness_id}", f"cache-phase89-{harness_id}")
    if database["host"] != expected_hosts[0] or cache["host"] != expected_hosts[1]:
        refuse("service host does not bind to the declared ephemeral harness")
    for service in (database, cache):
        password_env = service["password_env"]
        if not isinstance(password_env, str) or not re.fullmatch(
            r"PHASE89_[A-Z0-9_]+", password_env
        ):
            refuse("service password must use a dedicated environment name")
        if not os.environ.get(password_env):
            refuse(f"missing credential environment: {password_env}")
    return HarnessConfiguration(database=database, cache=cache, harness_id=harness_id)


def apply_harness_environment(config: HarnessConfiguration) -> None:
    """Expose only the checked ephemeral targets before importing the application."""
    database, cache = config.database, config.cache
    os.environ.update(
        {
            "ROMM_DB_DRIVER": database["driver"],
            "DB_HOST": database["host"],
            "DB_PORT": str(database["port"]),
            "DB_NAME": database["name"],
            "DB_USER": database["user"],
            "DB_PASSWD": os.environ[database["password_env"]],
            "REDIS_HOST": cache["host"],
            "REDIS_PORT": str(cache["port"]),
            "REDIS_DB": str(cache["database"]),
            "REDIS_PASSWORD": os.environ[cache["password_env"]],
            "PYTHON_DOTENV_DISABLED": "1",
        }
    )


def percentile(samples: list[float], ratio: float) -> float | None:
    if not samples:
        return None
    ordered = sorted(samples)
    return round(ordered[min(len(ordered) - 1, int(len(ordered) * ratio))], 4)


class SqlObservation:
    """Capture bounded, value-free statements and supported plans from one run."""

    def __init__(self) -> None:
        self.counts: Counter[str] = Counter()
        self.plans: dict[str, list[str]] = {}
        self._capturing_plan = False

    @staticmethod
    def fingerprint(statement: str) -> str:
        normalized = FINGERPRINT_SPACE.sub(
            " ", FINGERPRINT_LITERAL.sub("?", statement)
        ).strip()
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    def before_execute(
        self,
        connection: Any,
        _cursor: Any,
        statement: str,
        parameters: Any,
        _context: Any,
        _executemany: bool,
    ) -> None:
        if self._capturing_plan:
            return
        fingerprint = self.fingerprint(statement)
        self.counts[fingerprint] += 1
        if (
            not statement.lstrip().upper().startswith("SELECT")
            or fingerprint in self.plans
        ):
            return
        if len(self.plans) >= 20:
            return
        self._capturing_plan = True
        try:
            rows = connection.exec_driver_sql(
                "EXPLAIN " + statement, parameters
            ).fetchall()
            self.plans[fingerprint] = [
                hashlib.sha256(repr(tuple(row)).encode()).hexdigest()[:16]
                for row in rows[:10]
            ]
        except Exception:
            self.plans[fingerprint] = ["unsupported"]
        finally:
            self._capturing_plan = False


def run_profile(
    *,
    fixture: dict[str, Any],
    scale_name: str,
    config: HarnessConfiguration,
    source: SourceCheckout,
) -> dict[str, Any]:
    """Exercise unmodified resolver and bounded operator projection under load."""
    apply_harness_environment(config)
    import_source_modules(source)
    from sqlalchemy import event
    from sqlalchemy.engine import Engine

    from handler.metadata.learning import MetadataLearningRepository
    from handler.redis_handler import (
        default_queue,
        high_prio_queue,
        low_prio_queue,
    )
    from handler.scan_metadata_context import (
        _SCAN_DECISION_RESOLVER,
        _resolve_learning_decision,
    )

    telemetry_source, cache_metrics = configure_resolver_cache_telemetry(
        _SCAN_DECISION_RESOLVER
    )
    scale = fixture["scales"][scale_name]
    observation = SqlObservation()
    event.listen(Engine, "before_cursor_execute", observation.before_execute)
    platform = SimpleNamespace(id=1, slug="phase89-profile")
    scan_samples: list[float] = []
    ui_samples: list[float] = []
    started = perf_counter_ns()

    def scan(index: int) -> float:
        begun = perf_counter_ns()
        _resolve_learning_decision(
            platform=platform,
            fs_name=f"phase89-{scale_name}-{index:06d}",
            fs_name_no_tags=f"phase89-{scale_name}-{index:06d}",
        )
        return (perf_counter_ns() - begun) / 1_000_000

    def ui_read(_: int) -> float:
        begun = perf_counter_ns()
        MetadataLearningRepository().active_links(limit=50, is_admin=True)
        return (perf_counter_ns() - begun) / 1_000_000

    try:
        total_scans = (
            scale["concurrent_scan_workers"] * scale["scan_decisions_per_worker"]
        )
        with ThreadPoolExecutor(
            max_workers=scale["concurrent_scan_workers"]
        ) as workers:
            scan_samples = list(workers.map(scan, range(total_scans)))
            with ThreadPoolExecutor(
                max_workers=scale["ui_read_parallelism"]
            ) as ui_workers:
                ui_samples = list(
                    ui_workers.map(ui_read, range(scale["ui_read_samples"]))
                )
    finally:
        event.remove(Engine, "before_cursor_execute", observation.before_execute)

    elapsed_seconds = max((perf_counter_ns() - started) / 1_000_000_000, 0.0001)
    queue_counts = {
        queue.name: queue.count
        for queue in (high_prio_queue, default_queue, low_prio_queue)
    }
    cache_report = cache_metrics()
    return {
        "profile_version": fixture["profile_version"],
        "scale": scale_name,
        "fixture_kind": fixture["fixture_kind"],
        "source_revision": source.revision,
        "service_identity": hashlib.sha256(config.harness_id.encode()).hexdigest()[:16],
        "sql_fingerprints": dict(sorted(observation.counts.items())),
        "sql_statement_count": sum(observation.counts.values()),
        "supported_explain_plans": observation.plans,
        "scan_latency_ms": {
            "p50": percentile(scan_samples, 0.5),
            "p95": percentile(scan_samples, 0.95),
        },
        "scan_throughput_per_second": round(len(scan_samples) / elapsed_seconds, 2),
        "ui_read_latency_ms": {
            "p50": percentile(ui_samples, 0.5),
            "p95": percentile(ui_samples, 0.95),
        },
        "rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "cache_telemetry": {
            "source": telemetry_source,
            "decisions": cache_report["decisions"],
            "query_variants": cache_report["query_variants"],
        },
        "queue": {"counts": queue_counts},
        "hardware": {
            "cpu_count": os.cpu_count(),
            "machine": host_platform.machine(),
            "python": sys.version.split()[0],
        },
        "runtime_seconds": round(elapsed_seconds, 4),
        "open_proof_reason": None,
    }


def write_report(destination: Path, report: dict[str, Any], limit: int) -> None:
    """Refuse oversized evidence instead of silently truncating a report."""
    encoded = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    if len(encoded) > limit:
        refuse("structured report exceeds the reviewed byte limit")
    (destination / "phase89-learning-service-profile.json").write_bytes(encoded)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--service-config", type=Path, required=True)
    parser.add_argument("--source-checkout", type=Path, required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--scale", choices=("100k", "500k"), required=True)
    args = parser.parse_args()
    fixture = load_fixture(args.fixture)
    destination = disposable_output_directory(args.output_dir)
    harness = load_harness(args.service_config, fixture)
    source = load_source_checkout(args.source_checkout, args.source_revision)
    report = run_profile(
        fixture=fixture,
        scale_name=args.scale,
        config=harness,
        source=source,
    )
    write_report(destination, report, fixture["limits"]["max_report_bytes"])
    print(
        json.dumps(
            {"profile_version": fixture["profile_version"], "scale": args.scale},
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
