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
import resource
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Barrier
from time import perf_counter_ns
from typing import Any, Callable

from phase89_profile_compatibility_cache import CompatibilityTelemetryCache
from phase89_profile_keys import smoke_case_for_index, source_context
from phase89_profile_report_contract import (
    queue_observations,
    safe_host_metadata,
    validate_report_contract,
)
from phase89_profile_setup import (
    HarnessConfiguration,
    SourceCheckout,
    apply_harness_environment,
    disposable_output_directory,
    import_source_modules,
    load_fixture,
    load_harness,
    load_source_checkout,
    refuse,
)
from phase89_profile_sql_observation import SqlObservation

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tools" / "phase89_learning_service_profile_fixture.json"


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


def percentile(samples: list[float], ratio: float) -> float | None:
    if not samples:
        return None
    ordered = sorted(samples)
    return round(ordered[min(len(ordered) - 1, int(len(ordered) * ratio))], 4)


@dataclass(frozen=True)
class WorkloadResult:
    """Bounded measurements for one named workload released with its peer."""

    name: str
    scheduled: int
    completed: int
    started_ns: int
    finished_ns: int
    samples_ms: list[float]

    def report(self) -> dict[str, int | str | float]:
        """Return timestamps and counts without application values."""
        return {
            "name": self.name,
            "scheduled": self.scheduled,
            "completed": self.completed,
            "started_ns": self.started_ns,
            "finished_ns": self.finished_ns,
            "duration_ms": round((self.finished_ns - self.started_ns) / 1_000_000, 4),
        }


def run_concurrent_workloads(
    *,
    scan: Callable[[int], float],
    repository_read: Callable[[int], float],
    scan_workers: int,
    scan_count: int,
    repository_workers: int,
    repository_count: int,
) -> tuple[WorkloadResult, WorkloadResult, float]:
    """Run resolver scans and repository reads from one coordinated release point."""
    release = Barrier(3)

    def execute(
        name: str, operation: Callable[[int], float], workers: int, count: int
    ) -> WorkloadResult:
        release.wait()
        started_ns = perf_counter_ns()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            samples = list(pool.map(operation, range(count)))
        finished_ns = perf_counter_ns()
        return WorkloadResult(
            name=name,
            scheduled=count,
            completed=len(samples),
            started_ns=started_ns,
            finished_ns=finished_ns,
            samples_ms=samples,
        )

    with ThreadPoolExecutor(max_workers=2) as coordinators:
        scan_future = coordinators.submit(
            execute, "scan_decisions", scan, scan_workers, scan_count
        )
        repository_future = coordinators.submit(
            execute,
            "repository_active_links",
            repository_read,
            repository_workers,
            repository_count,
        )
        release.wait()
        scan_result = scan_future.result()
        repository_result = repository_future.result()
    overlap_ns = min(scan_result.finished_ns, repository_result.finished_ns) - max(
        scan_result.started_ns, repository_result.started_ns
    )
    if overlap_ns <= 0:
        raise ValueError("Phase89 isolated profile refused: workload overlap is zero")
    return scan_result, repository_result, round(overlap_ns / 1_000_000, 4)


def observe_smoke_case(
    *,
    index: int,
    decision: Any,
    repository: Any,
    platform_id: int,
    source_context_value: str,
) -> tuple[str, dict[str, object]] | None:
    """Record a bounded smoke contract from the resolver's actual read results."""
    case = smoke_case_for_index(index)
    if case is None:
        return None
    case_name, expected = case
    expected_level = expected["level"]
    expected_target = expected["target_present"]
    expected_exact_links = expected["exact_links"]
    expected_candidates = expected["candidates"]
    assert isinstance(expected_level, str)
    assert isinstance(expected_target, bool)
    assert isinstance(expected_exact_links, int)
    assert isinstance(expected_candidates, int)
    exact_links = repository.exact_links(
        platform_id=platform_id, source_context=source_context_value
    )
    candidates = repository.candidates(
        platform_id=platform_id, source_context=source_context_value, limit=24
    )
    actual: dict[str, object] = {
        "level": decision.level.value,
        "reason_count": len(decision.reasons),
        "reasons": list(decision.reasons),
        "target_present": decision.target is not None,
        "exact_links": len(exact_links),
        "candidates": len(candidates),
        "case": case_name,
        "expected": expected,
    }
    actual["contract_satisfied"] = (
        decision.level.value == expected_level
        and (decision.target is not None) == expected_target
        and len(exact_links) == expected_exact_links
        and len(candidates) == expected_candidates
    )
    return case_name, actual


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
    from models.platform import Platform

    telemetry_source, cache_metrics = configure_resolver_cache_telemetry(
        _SCAN_DECISION_RESOLVER
    )
    scale = fixture["scales"][scale_name]
    observation = SqlObservation()
    event.listen(Engine, "before_cursor_execute", observation.before_execute)
    platform = Platform(
        id=1,
        slug="phase89-profile",
        fs_slug="phase89-profile",
        name="Phase 89 profile",
    )
    started = perf_counter_ns()
    resource_before = resource.getrusage(resource.RUSAGE_SELF)

    observed_decisions: dict[str, dict[str, object]] = {}
    repository = MetadataLearningRepository()
    # Surface a broken isolated projection instead of letting the scan fallback
    # hide it as an ordinary open decision.
    repository.ensure_current_state()
    if repository.model_state() is None:
        raise ValueError("Phase89 isolated profile refused: model state is absent")

    def scan(index: int) -> float:
        begun = perf_counter_ns()
        context = source_context(scale_name, index % scale["game_count"])
        decision = _resolve_learning_decision(
            platform=platform,
            fs_name=context,
            fs_name_no_tags=context,
        )
        if scale_name == "smoke":
            observation = observe_smoke_case(
                index=index,
                decision=decision,
                repository=repository,
                platform_id=platform.id,
                source_context_value=context,
            )
            if observation is not None:
                case_name, actual = observation
                observed_decisions[case_name] = actual
        return (perf_counter_ns() - begun) / 1_000_000

    def repository_read(_: int) -> float:
        begun = perf_counter_ns()
        MetadataLearningRepository().active_links(limit=50, is_admin=True)
        return (perf_counter_ns() - begun) / 1_000_000

    try:
        total_scans = (
            scale["concurrent_scan_workers"] * scale["scan_decisions_per_worker"]
        )
        scan_result, repository_result, overlap_ms = run_concurrent_workloads(
            scan=scan,
            repository_read=repository_read,
            scan_workers=scale["concurrent_scan_workers"],
            scan_count=total_scans,
            repository_workers=scale["repository_probe_parallelism"],
            repository_count=scale["repository_probe_samples"],
        )
    finally:
        event.remove(Engine, "before_cursor_execute", observation.before_execute)

    sql_counts, sql_plans = observation.snapshot()
    elapsed_seconds = max((perf_counter_ns() - started) / 1_000_000_000, 0.0001)
    cpu_seconds = max(
        (resource.getrusage(resource.RUSAGE_SELF).ru_utime - resource_before.ru_utime)
        + (
            resource.getrusage(resource.RUSAGE_SELF).ru_stime - resource_before.ru_stime
        ),
        0.0,
    )
    cache_report = cache_metrics()
    return {
        "profile_version": fixture["profile_version"],
        "scale": scale_name,
        "fixture_kind": fixture["fixture_kind"],
        "source_revision": source.revision,
        "service_identity": hashlib.sha256(config.harness_id.encode()).hexdigest()[:16],
        "profile_volume": dict(scale),
        "profile_limits": dict(fixture["limits"]),
        "output_bounds": {
            "max_response_bytes": fixture["limits"]["max_response_bytes"],
            "max_report_bytes": fixture["limits"]["max_report_bytes"],
        },
        "sql_fingerprints": dict(sorted(sql_counts.items())),
        "sql_statement_count": sum(sql_counts.values()),
        "supported_explain_plans": sql_plans,
        "observed_decisions": observed_decisions,
        "scan_latency_ms": {
            "p50": percentile(scan_result.samples_ms, 0.5),
            "p95": percentile(scan_result.samples_ms, 0.95),
        },
        "scan_throughput_per_second": round(
            scan_result.completed
            / max(
                (scan_result.finished_ns - scan_result.started_ns) / 1_000_000_000,
                0.0001,
            ),
            2,
        ),
        "repository_read_latency_ms": {
            "p50": percentile(repository_result.samples_ms, 0.5),
            "p95": percentile(repository_result.samples_ms, 0.95),
        },
        "workloads": {
            "scan": scan_result.report(),
            "repository_read": repository_result.report(),
            "overlap_ms": overlap_ms,
        },
        "rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "cpu_seconds": round(cpu_seconds, 4),
        "resource_budget": {
            "max_cpu_seconds": fixture["limits"]["max_cpu_seconds"],
            "max_rss_kib": fixture["limits"]["max_rss_kib"],
            "max_runtime_seconds": fixture["limits"]["max_runtime_seconds"],
        },
        "cache_telemetry": {
            "source": telemetry_source,
            "decisions": cache_report["decisions"],
            "query_variants": cache_report["query_variants"],
        },
        "comparison_diagnostics": {
            "telemetry_mode": (
                "native_bounded"
                if telemetry_source == "native_bounded_cache"
                else "compatibility_only"
            ),
            "cache_telemetry_native": telemetry_source == "native_bounded_cache",
            "main_product_modified": False,
        },
        "queue": queue_observations((high_prio_queue, default_queue, low_prio_queue)),
        "hardware": safe_host_metadata(),
        "runtime_seconds": round(elapsed_seconds, 4),
        "open_proof_reason": None,
    }


def write_report(
    destination: Path, report: dict[str, Any], fixture: dict[str, Any]
) -> None:
    """Refuse oversized evidence instead of silently truncating a report."""
    validate_report_contract(fixture, report)
    encoded = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    if len(encoded) > fixture["limits"]["max_report_bytes"]:
        refuse("structured report exceeds the reviewed byte limit")
    (destination / "phase89-learning-service-profile.json").write_bytes(encoded)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--service-config", type=Path, required=True)
    parser.add_argument("--source-checkout", type=Path, required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--scale", choices=("smoke", "100k", "500k"), required=True)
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
    write_report(destination, report, fixture)
    print(
        json.dumps(
            {"profile_version": fixture["profile_version"], "scale": args.scale},
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
