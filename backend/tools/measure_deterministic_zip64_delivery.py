#!/usr/bin/env python3
"""Stable CLI entry point for the disposable deterministic ZIP64 measurement."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import signal
import tempfile
import uuid
from contextlib import suppress
from pathlib import Path
from typing import cast

from deterministic_zip64_harness_protocol import IfRangeDiagnosticReceipt, protocol
from deterministic_zip64_harness_runtime import (
    provision_rom,
    start_api,
    trace_bootstrap,
)
from deterministic_zip64_harness_support import (
    LARGE_SIZE,
    app_env,
    base_env,
    command,
    compose_base,
    compose_file,
    migrations,
    port,
    prepare_cache_roots,
    receipt_detail,
    safe_root,
    wait_database_ready,
    wait_services,
    write_fixture,
)


def failure_diagnostic(stage: str, error: Exception, root: Path) -> str:
    """Return receipt-safe failure classes without exposing fixture paths."""
    if stage in {"protocol", "if-range-diagnostic"}:
        return type(error).__name__.lower() + "-" + receipt_detail(error, root)
    message = str(error).lower()
    if stage == "api-start" and "did not become ready" in message:
        return "api-start-timeout"
    if stage == "provisioning" and message.startswith("isolated provisioning "):
        return message.removeprefix("isolated ")
    return type(error).__name__.lower() + "-" + receipt_detail(error, root)


def cleanup(
    root: Path,
    project: str,
    env: dict[str, str],
    process,
    storage: Path | None,
    keep_failure: bool,
    receipt: dict[str, object],
    nonce: str,
) -> bool:
    """Remove only disposable resources created by this run."""
    if process is not None:
        process.send_signal(signal.SIGTERM)
        with suppress(Exception):
            process.wait(timeout=15)
    if storage is not None:
        storage.chmod(0o700)
    try:
        command(
            compose_base(root, project) + ["down", "--volumes", "--remove-orphans"],
            cwd=Path(__file__).resolve().parents[2],
            env=env,
            timeout=180,
        )
    except Exception as error:
        receipt["cleanup_error"] = type(error).__name__ + ": " + str(error)
        return True
    if not (keep_failure and "failure" in receipt):
        shutil.rmtree(root)
        receipt["cleanup"] = "root and compose volumes removed"
    else:
        keep = Path(os.environ.get("TMPDIR", tempfile.gettempdir())) / "ki-uat-keep"
        keep.mkdir(exist_ok=True)
        (keep / ("phase-56-" + nonce + ".txt")).write_text(str(root) + "\n")
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--receipt")
    parser.add_argument("--keep-on-failure", action="store_true")
    parser.add_argument("--stop-after-provisioning", action="store_true")
    parser.add_argument("--stop-after-api-start", action="store_true")
    parser.add_argument("--stop-after-if-range-diagnostic", action="store_true")
    args = parser.parse_args()
    root = safe_root(args.root)
    receipt_path = safe_root(args.receipt) if args.receipt else None
    if receipt_path == root:
        raise ValueError("--receipt must differ from --root")
    nonce = uuid.uuid4().hex[:12]
    project = "za-p56-" + nonce
    docker_env = base_env()
    process = storage = marker = trace = factory = caches = None
    stage = "fixture"
    receipt: dict[str, object] = {"manual_only": True, "browser_uat": "not-run"}

    def publish() -> None:
        encoded = json.dumps(receipt, sort_keys=True)
        if receipt_path is not None:
            receipt_path.write_text(encoded + "\n")
        print(encoded, flush=True)

    try:
        root.mkdir(mode=0o700)
        source, inventory = write_fixture(root)
        caches = prepare_cache_roots(root)
        storage = source.parent.parent
        storage.chmod(0o555)
        marker, trace, factory = trace_bootstrap(root)
        receipt["fixture"] = {
            "large_member_bytes": LARGE_SIZE,
            "large_member_sha256": next(
                row["sha256"] for row in inventory if row["size_bytes"] == LARGE_SIZE
            ),
            "member_count": len(inventory),
            "sparse_fixture": "4-MiB logical blocks contain deterministic nonzero markers",
        }
        publish()
        stage = "services"
        compose_file(root, nonce)
        wait_services(root, project, nonce, docker_env)
        postgres = port(root, project, "postgres", 5432, docker_env)
        env = app_env(
            root,
            nonce,
            port(root, project, "mariadb", 3306, docker_env),
            port(root, project, "redis", 6379, docker_env),
        )
        wait_database_ready(env, postgres)
        stage = "migrations"
        receipt["migrations"] = migrations(env, postgres, nonce)
        publish()
        stage = "provisioning"
        password = secrets.token_urlsafe(32)
        rom_id = provision_rom(source, inventory, password, env)
        if not rom_id.isdigit():
            raise RuntimeError("isolated ROM provisioning failed")
        receipt["provisioning"] = "pass"
        if args.stop_after_provisioning:
            receipt["measurement"] = "stopped-after-provisioning"
        else:
            stage = "api-start"
            process = start_api(root, env, marker, trace, factory)
            receipt["api_start"] = "pass"
            if json.loads(factory.read_text(encoding="utf-8"))["transfer_limit"] != 4:
                raise RuntimeError("isolated transfer limit was not applied")
            receipt["transfer_limit"] = "pass"
            if args.stop_after_api_start:
                receipt["measurement"] = "stopped-after-api-start"
            elif args.stop_after_if_range_diagnostic:
                stage = "if-range-diagnostic"
                current = cast(
                    IfRangeDiagnosticReceipt,
                    protocol(
                        root,
                        inventory,
                        password,
                        rom_id,
                        env,
                        source,
                        storage,
                        process.pid,
                        marker,
                        trace,
                        caches,
                        if_range_diagnostic_only=True,
                    ),
                )
                receipt["if_range_diagnostic"] = current
                if (
                    current["initial"]["status"] != 206
                    or current["match"]["status"] != 206
                    or not current["match"]["etag_matches_initial"]
                ):
                    raise RuntimeError("if-range-diagnostic-match")
                receipt["measurement"] = "stopped-after-if-range-diagnostic"
            else:
                stage = "protocol"
                receipt["protocol"] = protocol(
                    root,
                    inventory,
                    password,
                    rom_id,
                    env,
                    source,
                    storage,
                    process.pid,
                    marker,
                    trace,
                    caches,
                )
        receipt["cleanup"] = "pending"
    except Exception as error:
        receipt["failure"] = {
            "stage": stage,
            "diagnostic": failure_diagnostic(stage, error, root),
        }
        publish()
    finally:
        cleanup_failed = cleanup(
            root,
            project,
            docker_env,
            process,
            storage,
            args.keep_on_failure,
            receipt,
            nonce,
        )
    publish()
    return 1 if "failure" in receipt or cleanup_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
