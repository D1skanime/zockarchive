"""Value-free report helpers for the isolated Phase 89 service profiler."""

from __future__ import annotations

import os
import platform as host_platform
import sys
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from typing import Any


def safe_host_metadata() -> dict[str, Any]:
    """Return only fixed host facts and selected installed package identities."""
    try:
        physical_memory_bytes = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (AttributeError, OSError, ValueError):
        physical_memory_bytes = None
    dependencies: dict[str, str] = {}
    for name in ("SQLAlchemy", "redis", "rq"):
        try:
            dependencies[name] = version(name)
        except PackageNotFoundError:
            continue
    return {
        "cpu_count": os.cpu_count(),
        "machine": host_platform.machine(),
        "physical_memory_bytes": physical_memory_bytes,
        "os_family": host_platform.system(),
        "os_release": host_platform.release(),
        "python": sys.version.split()[0],
        "dependencies": dependencies,
    }


def queue_observations(queues: tuple[Any, ...]) -> dict[str, Any]:
    """Summarize queue depth and oldest age without retaining job identity."""
    observations: dict[str, Any] = {
        "counts": {queue.name: queue.count for queue in queues}
    }
    if not any(observations["counts"].values()):
        return observations | {
            "oldest_job_age_seconds": None,
            "oldest_job_age_status": "empty",
        }
    try:
        jobs = [job for queue in queues for job in queue.get_jobs(offset=0, length=1)]
        timestamps = [job.enqueued_at for job in jobs if job.enqueued_at is not None]
        if not timestamps:
            raise ValueError("oldest job timestamp is unavailable")
        oldest = min(
            timestamp.replace(tzinfo=UTC) if timestamp.tzinfo is None else timestamp
            for timestamp in timestamps
        )
    except Exception:  # Queue backends can expose different transport exceptions.
        return observations | {
            "oldest_job_age_seconds": None,
            "oldest_job_age_status": "unavailable",
        }
    age = max((datetime.now(UTC) - oldest).total_seconds(), 0.0)
    return observations | {
        "oldest_job_age_seconds": round(age, 4),
        "oldest_job_age_status": "available",
    }


def validate_report_contract(fixture: dict[str, Any], report: dict[str, Any]) -> None:
    """Fail closed when a reviewed value-free report field is not emitted."""
    for field in fixture["required_report_fields"]:
        value: Any = report
        for part in field.split("."):
            if not isinstance(value, dict) or part not in value:
                raise ValueError(
                    f"Phase89 isolated profile refused: report lacks required field: {field}"
                )
            value = value[part]
    if report["scale"] == "smoke" and not report.get("observed_decisions"):
        raise ValueError(
            "Phase89 isolated profile refused: smoke lacks observed decisions"
        )
    workloads = report["workloads"]
    scan, repository = workloads["scan"], workloads["repository_read"]
    for workload in (scan, repository):
        if (
            workload["scheduled"] <= 0
            or workload["completed"] != workload["scheduled"]
            or workload["started_ns"] <= 0
            or workload["finished_ns"] < workload["started_ns"]
            or workload["duration_ms"] < 0
        ):
            raise ValueError(
                "Phase89 isolated profile refused: invalid workload counters"
            )
    if workloads["overlap_ms"] <= 0:
        raise ValueError("Phase89 isolated profile refused: workload overlap is zero")
    expected_overlap_ns = min(scan["finished_ns"], repository["finished_ns"]) - max(
        scan["started_ns"], repository["started_ns"]
    )
    if expected_overlap_ns <= 0:
        raise ValueError(
            "Phase89 isolated profile refused: workload windows do not overlap"
        )
    if (
        scan["name"] != "scan_decisions"
        or repository["name"] != "repository_active_links"
    ):
        raise ValueError("Phase89 isolated profile refused: workload names are invalid")
    expected_overlap_ms = round(expected_overlap_ns / 1_000_000, 4)
    if workloads["overlap_ms"] != expected_overlap_ms:
        raise ValueError(
            "Phase89 isolated profile refused: overlap measurement mismatch"
        )
    limits = report["resource_budget"]
    if (
        report["cpu_seconds"] > limits["max_cpu_seconds"]
        or report["rss_kib"] > limits["max_rss_kib"]
        or report["runtime_seconds"] > limits["max_runtime_seconds"]
    ):
        raise ValueError("Phase89 isolated profile refused: resource budget exceeded")
    diagnostics = report["comparison_diagnostics"]
    native = diagnostics["cache_telemetry_native"]
    if diagnostics["telemetry_mode"] not in {"native_bounded", "compatibility_only"}:
        raise ValueError("Phase89 isolated profile refused: unknown telemetry mode")
    if native != (report["cache_telemetry"]["source"] == "native_bounded_cache"):
        raise ValueError("Phase89 isolated profile refused: telemetry mode mismatch")
