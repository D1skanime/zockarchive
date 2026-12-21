#!/usr/bin/env python3
"""Run a bounded, sanitized development-only connection timing comparison.

This tool records evidence for the controlled workload only. It is neither a
production benchmark nor proof of a media-delivery cause. It never accepts
credentials, response bodies, storage paths, provider targets, or Docker
controls, and it writes receipts only below the disposable ``TMPDIR`` root.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

MANIFEST_NAME = "phase80-manifest.json"
RECEIPT_NAME = "phase80-receipt.json"
MAX_REQUESTS = 12
MAX_CONCURRENCY = 2
MAX_TIMEOUT_SECONDS = 10
SAFE_CONTROL_ROUTES = ("/heartbeat", "/setup/status")
MEDIA_ROUTE = re.compile(r"^/api/roms/[0-9]+/media/[0-9]+/content$")
SECRET_MARKERS = ("authorization", "cookie", "token", "password", "secret")
FORBIDDEN_MARKERS = ("portainer", "docker", "nas", "provider")


def tmp_root() -> Path:
    """Return the required disposable job directory, rejecting implicit defaults."""
    value = os.environ.get("TMPDIR")
    if not value:
        raise ValueError("TMPDIR must name the disposable job temporary directory")
    root = Path(value).resolve()
    if not root.is_dir():
        raise ValueError("TMPDIR must exist as a directory")
    return root


def child_of_tmp(raw_path: str | Path, *, allow_root: bool = False) -> Path:
    """Resolve a path and ensure it remains within TMPDIR with a real boundary."""
    root = tmp_root()
    candidate = Path(raw_path).resolve()
    if candidate == root and allow_root:
        return candidate
    if root not in candidate.parents:
        raise ValueError("paths must be children of TMPDIR")
    return candidate


def output_dir(raw_path: str) -> Path:
    destination = child_of_tmp(raw_path)
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def contains_forbidden(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            contains_forbidden(key) or contains_forbidden(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(contains_forbidden(item) for item in value)
    if isinstance(value, str):
        lowered = value.lower()
        return any(marker in lowered for marker in SECRET_MARKERS + FORBIDDEN_MARKERS)
    return False


def safe_dev_base_url(raw_url: str) -> str:
    """Accept only an explicit HTTP loopback Dev origin without credentials."""
    parsed = urllib.parse.urlsplit(raw_url)
    if (
        parsed.scheme != "http"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Dev base URL must be a credential-free HTTP origin")
    if parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Dev base URL must use a loopback host")
    if parsed.path not in {"", "/"}:
        raise ValueError("Dev base URL must not contain a path")
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, "", "", ""))


def safe_media_route(route: str) -> str:
    if not MEDIA_ROUTE.fullmatch(route):
        raise ValueError("media route must be an approved relative owned-media route")
    return route


def digest(value: dict[str, Any]) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def preflight(manifest_path: Path, receipt_dir: Path) -> dict[str, Any]:
    """Build exactly one ready manifest only from explicit safe Dev environment input."""
    if manifest_path.name != MANIFEST_NAME:
        raise ValueError(f"manifest must be named {MANIFEST_NAME}")
    if manifest_path.exists():
        raise ValueError("manifest already exists and must remain immutable")

    raw_base_url = os.environ.get("PHASE80_DEV_BASE_URL")
    raw_media_route = os.environ.get("PHASE80_DEV_MEDIA_ROUTE")
    if not raw_base_url or not raw_media_route:
        result = {
            "classification": "inconclusive",
            "preflight": "inconclusive, remediation blocked",
            "reason": "No explicitly approved loopback Dev base URL and owned-media route were available.",
            "requests_sent": 0,
            "source": "environment preflight only",
        }
        write_json(receipt_dir / RECEIPT_NAME, result)
        return result

    base_url = safe_dev_base_url(raw_base_url)
    media_route = safe_media_route(raw_media_route)
    manifest = {
        "byte_buckets": ["small"],
        "controls": list(SAFE_CONTROL_ROUTES),
        "dev_base_url": base_url,
        "direct_or_proxy": "direct",
        "max_concurrency": MAX_CONCURRENCY,
        "max_items": 1,
        "max_requests": MAX_REQUESTS,
        "media": [{"id": "dev-media-1", "route": media_route, "byte_bucket": "small"}],
        "request_timeout_seconds": MAX_TIMEOUT_SECONDS,
        "stop_conditions": [
            "first transport failure",
            "first 5xx response",
            "request budget",
            "time budget",
        ],
        "time_budget_seconds": 30,
        "version": 1,
    }
    if contains_forbidden(manifest):
        raise ValueError("manifest contains forbidden diagnostic input")
    write_json(manifest_path, manifest)
    result = {
        "classification": "ready",
        "manifest_digest": digest(manifest),
        "preflight": "ready",
        "requests_sent": 0,
        "source": "explicit loopback Dev environment input",
    }
    write_json(receipt_dir / RECEIPT_NAME, result)
    return result


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    if manifest_path.name != MANIFEST_NAME:
        raise ValueError(f"manifest must be named {MANIFEST_NAME}")
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or contains_forbidden(raw):
        raise ValueError("manifest must be a sanitized object")
    if raw.get("version") != 1 or raw.get("max_items") != 1:
        raise ValueError("manifest has an unsupported item limit")
    if (
        not isinstance(raw.get("max_requests"), int)
        or not 1 <= raw["max_requests"] <= MAX_REQUESTS
    ):
        raise ValueError("manifest request budget is unsafe")
    if (
        not isinstance(raw.get("max_concurrency"), int)
        or not 1 <= raw["max_concurrency"] <= MAX_CONCURRENCY
    ):
        raise ValueError("manifest concurrency is unsafe")
    if (
        not isinstance(raw.get("request_timeout_seconds"), int)
        or not 1 <= raw["request_timeout_seconds"] <= MAX_TIMEOUT_SECONDS
    ):
        raise ValueError("manifest timeout is unsafe")
    if raw.get("direct_or_proxy") not in {"direct", "proxy"}:
        raise ValueError("manifest path label is unsafe")
    safe_dev_base_url(str(raw.get("dev_base_url", "")))
    if raw.get("controls") != list(SAFE_CONTROL_ROUTES):
        raise ValueError("manifest control routes are not approved")
    media = raw.get("media")
    if not isinstance(media, list) or len(media) != 1:
        raise ValueError("manifest must contain one opaque media identifier")
    if media[0].get("id") != "dev-media-1" or media[0].get(
        "byte_bucket"
    ) not in raw.get("byte_buckets", []):
        raise ValueError("manifest media identity or byte bucket is unsafe")
    safe_media_route(str(media[0].get("route", "")))
    return raw


def request_sample(
    base_url: str, route: str, timeout: int, label: str, path_label: str
) -> dict[str, Any]:
    started = time.monotonic()
    try:
        parsed = urllib.parse.urlsplit(safe_dev_base_url(base_url))
        host = parsed.hostname
        if host is None:
            raise ValueError("Dev base URL must include a loopback host")
        connection = http.client.HTTPConnection(host, parsed.port, timeout=timeout)
        connection.request("GET", route)
        response = connection.getresponse()
        try:
            elapsed_ms = round((time.monotonic() - started) * 1000, 2)
            return {
                "bytes": int(response.headers.get("Content-Length", "0")),
                "elapsed_ms": elapsed_ms,
                "http_status": response.status,
                "path_label": path_label,
                "route_class": label,
                "ttfb_ms": None,
            }
        finally:
            response.close()
            connection.close()
    except (OSError, http.client.HTTPException, TimeoutError, ValueError) as error:
        return {
            "elapsed_ms": round((time.monotonic() - started) * 1000, 2),
            "error_class": type(error).__name__,
            "path_label": path_label,
            "route_class": label,
            "ttfb_ms": None,
        }


def run_baseline(manifest_path: Path, receipt_dir: Path) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    started = time.monotonic()
    samples: list[dict[str, Any]] = []
    stages = [
        [("control", SAFE_CONTROL_ROUTES[0]), ("control", SAFE_CONTROL_ROUTES[1])],
        [("media-only", manifest["media"][0]["route"])] * manifest["max_concurrency"],
        [
            ("mixed-control", SAFE_CONTROL_ROUTES[0]),
            ("mixed-media", manifest["media"][0]["route"]),
        ],
    ]
    stop_condition = "completed bounded matrix"
    for stage in stages:
        if time.monotonic() - started >= manifest["time_budget_seconds"]:
            stop_condition = "time budget"
            break
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=manifest["max_concurrency"]
        ) as executor:
            futures = [
                executor.submit(
                    request_sample,
                    manifest["dev_base_url"],
                    route,
                    manifest["request_timeout_seconds"],
                    label,
                    manifest["direct_or_proxy"],
                )
                for label, route in stage
            ]
            stage_samples = [future.result() for future in futures]
        samples.extend(stage_samples)
        if any(
            "error_class" in sample or sample.get("http_status", 500) >= 500
            for sample in stage_samples
        ):
            stop_condition = "instability stop condition"
            break
    result = {
        "classification": "correlation only",
        "manifest_digest": digest(manifest),
        "mode": "baseline",
        "observations": {
            "application": "not inspected",
            "host": "not inspected",
            "network": manifest["direct_or_proxy"],
        },
        "samples": samples,
        "stop_condition": stop_condition,
    }
    write_json(receipt_dir / RECEIPT_NAME, result)
    return result


def cleanup(manifest_path: Path, receipt_dir: Path) -> None:
    """Remove only the exact named manifest and owned Phase 80 receipt directory."""
    if manifest_path.name != MANIFEST_NAME or receipt_dir.name != "phase80-measurement":
        raise ValueError("cleanup accepts only owned Phase 80 temporary artifacts")
    manifest_path.unlink(missing_ok=True)
    receipt = receipt_dir / RECEIPT_NAME
    receipt.unlink(missing_ok=True)
    if receipt_dir.exists() and not any(receipt_dir.iterdir()):
        receipt_dir.rmdir()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest", required=True, help="TMPDIR/phase80-manifest.json"
    )
    parser.add_argument(
        "--output-dir", required=True, help="TMPDIR/phase80-measurement"
    )
    parser.add_argument(
        "--preflight",
        action="store_true",
        help="Create the one immutable safe-Dev manifest when inputs qualify",
    )
    parser.add_argument(
        "--mode",
        choices=("baseline",),
        help="Run the finite timing matrix from an existing manifest",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Delete only the owned manifest and receipt artifacts",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    selected = sum(bool(value) for value in (args.preflight, args.mode, args.cleanup))
    if selected != 1:
        raise ValueError("select exactly one of --preflight, --mode, or --cleanup")
    manifest_path = child_of_tmp(args.manifest)
    receipt_dir = output_dir(args.output_dir)
    if args.cleanup:
        cleanup(manifest_path, receipt_dir)
        print(json.dumps({"cleanup": "complete"}, sort_keys=True))
        return 0
    result = (
        preflight(manifest_path, receipt_dir)
        if args.preflight
        else run_baseline(manifest_path, receipt_dir)
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"phase80 measurement rejected: {error}", file=sys.stderr)
        raise SystemExit(2) from error
