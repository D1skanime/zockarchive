"""Disposable D-11 observations for the deterministic ZIP64 manual harness.

This module is intentionally tool-only. It keeps lifecycle and resource
measurements out of the delivery runtime while returning path-free receipt data.
"""

from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable


def process_snapshot(pid: int) -> dict[str, int]:
    """Return Linux process resource counters without exposing filesystem paths."""
    status = Path(f"/proc/{pid}/status").read_text(encoding="utf-8")
    rss_kib = next(
        int(line.split()[1])
        for line in status.splitlines()
        if line.startswith("VmRSS:")
    )
    return {
        "rss_kib": rss_kib,
        "descriptor_count": len(list(Path(f"/proc/{pid}/fd").iterdir())),
    }


def _await_descriptor_baseline(
    pid: int, baseline: int, scenario: str, timeout: float = 5
) -> dict[str, int]:
    deadline = time.monotonic() + timeout
    latest = process_snapshot(pid)
    while latest["descriptor_count"] != baseline and time.monotonic() < deadline:
        time.sleep(0.1)
        latest = process_snapshot(pid)
    if latest["descriptor_count"] != baseline:
        raise RuntimeError(f"{scenario}-descriptor-cleanup-failed")
    return latest


def _manifest(client: Any, rom_id: str) -> str:
    response = client.post(
        f"/api/roms/{rom_id}/download-manifests", json={"whole_folder": True}
    )
    if not response.is_success:
        raise RuntimeError(f"d11-manifest-status-{response.status_code}")
    return "/api/download-manifests/" + response.json()["id"] + "/attachment"


def _status_after_first_chunk(client: Any, url: str, headers: dict[str, str]) -> int:
    with client.stream("GET", url, headers=headers) as response:
        if response.is_success:
            next(response.iter_bytes())
        return response.status_code


def _started_stream(client: Any, url: str, headers: dict[str, str]) -> tuple[int, str]:
    """Start one range stream and retain only its status and strong validator."""
    with client.stream("GET", url, headers=headers) as response:
        if response.is_success:
            next(response.iter_bytes())
        return response.status_code, response.headers.get("etag", "")


def _verified_block_trace(
    client: Any,
    url: str,
    trace_marker: Path,
    trace_path: Path,
    expected_start: int,
    expected_length: int,
) -> dict[str, object]:
    trace_path.write_text("", encoding="utf-8")
    trace_marker.touch()
    try:
        status = _status_after_first_chunk(
            client, url, {"Range": "bytes=4296015872-4296016127"}
        )
    finally:
        trace_marker.unlink(missing_ok=True)
    if status != 206:
        raise RuntimeError("d11-trace-range-status")
    rows = [
        json.loads(line)
        for line in trace_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    intervals = [{"start": row["start"], "length": row["length"]} for row in rows]
    block_size = 4 * 1024 * 1024
    expected_block_start = (expected_start // block_size) * block_size
    expected_block_length = block_size
    if not intervals or any(
        row["start"] != expected_block_start or row["length"] != expected_block_length
        for row in intervals
    ):
        raw_rows = [[row["start"], row["length"]] for row in intervals]
        raise RuntimeError(
            "d11-verified-source-block-mismatch"
            f" expected_block_start={expected_block_start}"
            f" expected_block_length={expected_block_length}"
            f" raw_intervals={json.dumps(raw_rows, separators=(',', ':'))}"
        )
    return {
        "request_range": "4296015872-4296016127",
        "member_relative_interval": {
            "start": expected_start,
            "length": expected_length,
        },
        "verified_block": {
            "start": expected_block_start,
            "length": expected_block_length,
        },
        "raw_source_reads": intervals,
        "source_read_bytes": sum(row["length"] for row in intervals),
        "no_prefix_read_before_verified_block": min(row["start"] for row in intervals)
        == expected_block_start,
    }


def observe(
    *,
    client: Any,
    rom_id: str,
    api_pid: int,
    expire_manifest: Callable[[str], None],
    expected_interval: Callable[[str], tuple[int, int]],
    mutate_source: Callable[[], None],
    trace_marker: Path,
    trace_path: Path,
) -> dict[str, object]:
    """Measure every D-11 case against one isolated, authorized API fixture."""
    baseline = process_snapshot(api_pid)
    baseline_fds = baseline["descriptor_count"]

    def cleaned(scenario: str) -> dict[str, int]:
        snapshot = _await_descriptor_baseline(api_pid, baseline_fds, scenario)
        return snapshot

    trace_url = _manifest(client, rom_id)
    interval_start, interval_length = expected_interval(trace_url)
    trace = _verified_block_trace(
        client,
        trace_url,
        trace_marker,
        trace_path,
        interval_start,
        interval_length,
    )
    trace_cleanup = cleaned("trace")

    concurrent_url = _manifest(client, rom_id)

    streams_started = threading.Barrier(5, timeout=30)
    release_streams = threading.Event()

    def ranged_request(_: int) -> int:
        with client.stream(
            "GET",
            concurrent_url,
            headers={"Range": "bytes=4294967296-4296015871"},
        ) as response:
            if response.is_success:
                next(response.iter_bytes())
            streams_started.wait()
            if not release_streams.wait(timeout=30):
                raise RuntimeError("d11-concurrency-release-timeout")
            return response.status_code

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(ranged_request, index) for index in range(4)]
        streams_started.wait()
        rss_samples = []
        for _ in range(4):
            rss_samples.append(process_snapshot(api_pid)["rss_kib"])
            time.sleep(0.05)
        release_streams.set()
        statuses = [future.result() for future in futures]
    if statuses != [206] * 4:
        raise RuntimeError("d11-concurrency-status")
    concurrency_cleanup = cleaned("concurrency")

    expiry_url = _manifest(client, rom_id)
    manifest_id = expiry_url.split("/")[3]
    expire_manifest(manifest_id)
    expiry_status = client.get(expiry_url).status_code
    if expiry_status != 410:
        raise RuntimeError("d11-expiry-status")
    expiry_cleanup = cleaned("expiry")

    abort_url = _manifest(client, rom_id)
    abort_status, abort_etag = _started_stream(
        client, abort_url, {"Range": "bytes=4294967296-"}
    )
    if abort_status != 206 or not abort_etag:
        raise RuntimeError("d11-abort-status")
    abort_cleanup = cleaned("abort")
    mutate_source()
    resume_range = "bytes=4294967296-4294967551"
    changed = client.get(
        abort_url,
        headers={"Range": resume_range, "If-Range": abort_etag},
    )
    changed_code = None
    if changed.headers.get("content-type", "").startswith("application/json"):
        detail = changed.json().get("detail", {})
        changed_code = detail.get("code") if isinstance(detail, dict) else None
    if changed.status_code != 409 or changed_code != "manifest_source_changed":
        raise RuntimeError("d11-source-change-status")
    source_cleanup = cleaned("source-change")

    return {
        "abort": {
            "status": abort_status,
            "bytes_started": True,
            "descriptor_count_after": abort_cleanup["descriptor_count"],
        },
        "source_change": {
            "resume_after_abort_status": changed.status_code,
            "resume_range": resume_range,
            "if_range_uses_original_strong_etag": True,
            "lifecycle_code": changed_code,
            "mixed_bytes_after_mutation": 0,
            "descriptor_count_after": source_cleanup["descriptor_count"],
        },
        "expiry": {
            "protected_route_status": expiry_status,
            "descriptor_count_after": expiry_cleanup["descriptor_count"],
        },
        "concurrency": {
            "bounded_requests": len(statuses),
            "statuses": statuses,
            "active_window_rss_sample_count": len(rss_samples),
            "active_window_peak_rss_kib": max(rss_samples),
            "descriptor_count_after": concurrency_cleanup["descriptor_count"],
        },
        "resources": {
            "baseline": baseline,
            "peak_rss_kib": max(rss_samples),
            "peak_rss_measurement": "sampled while four streams were open",
            "post_run": source_cleanup,
            "trace_descriptor_count_after": trace_cleanup["descriptor_count"],
        },
        "exact_source_read_trace": trace,
    }
