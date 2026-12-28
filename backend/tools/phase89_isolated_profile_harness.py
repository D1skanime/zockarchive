"""Run an owned MariaDB/Valkey Phase 89 smoke profile without host exposure."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess  # nosec B404 - fixed local Docker commands only
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from phase89_isolated_profile_runtime import run_source
from phase89_profile_setup import CONFIGURATION_ENVIRONMENT, load_fixture, refuse

MAIN_REVISION = "44262e34b8caf1276f7f41c1001469d564c5172a"
IMAGES = ("mariadb:11.3.2", "valkey/valkey:8", "pgdp-ci:latest")
SMOKE_RESERVE_BYTES = 128 * 1024 * 1024


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command, text=True, capture_output=True, check=False
    )  # nosec B603


def _engine() -> str:
    if not shutil.which("docker"):
        raise RuntimeError("docker unavailable")
    return "docker"


def _root() -> Path:
    base = Path(os.environ.get("TMPDIR", tempfile.gettempdir())).resolve()
    root = Path(tempfile.mkdtemp(prefix="za-phase89-smoke-", dir=base))
    root.chmod(0o700)
    return root


def _write(root: Path, payload: dict[str, Any]) -> None:
    path = root / "phase89-harness-manifest.json"
    existing = json.loads(path.read_text()) if path.exists() else {}
    path.write_text(json.dumps(existing | payload, indent=2, sort_keys=True) + "\n")
    path.chmod(0o600)


def _storage(engine: str) -> tuple[Path, int]:
    result = _run([engine, "info", "--format", "{{.DockerRootDir}}"])
    if result.returncode or not result.stdout.strip():
        raise RuntimeError("docker storage root is unavailable")
    root = Path(result.stdout.strip())
    return root, shutil.disk_usage(root).free


def _label(command: list[str]) -> str:
    if command[:3] == ["docker", "image", "inspect"]:
        return "docker image inspect <local-image>"
    if command[:2] == ["docker", "run"]:
        return "docker run <owned-service>"
    if command[:2] == ["docker", "exec"]:
        return "docker exec <owned-runner> <phase89-step>"
    if command[:2] == ["df", "-Pk"]:
        return "df -Pk <docker-storage-root>"
    return "phase89 owned harness step"


def _open(root: Path, scale: str, reason: str, command: list[str], **facts: Any) -> int:
    _write(
        root,
        {
            "status": "OPEN",
            "scale": scale,
            "reason": reason,
            "first_blocked_command": _label(command),
            "facts": facts,
            "updated_at": datetime.now(UTC).isoformat(),
        },
    )
    return 2


def _check_inputs(args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    if any(os.environ.get(name) for name in CONFIGURATION_ENVIRONMENT):
        refuse("inherited database, cache, or app configuration is not allowed")
    engine, fixture = _engine(), load_fixture(args.fixture)
    for image in IMAGES:
        if _run([engine, "image", "inspect", image]).returncode:
            raise RuntimeError(f"local image unavailable: {image}")
    for checkout, revision in (
        (args.main_checkout, MAIN_REVISION),
        (args.branch_checkout, args.branch_revision),
    ):
        result = _run(["git", "-C", str(checkout), "rev-parse", "HEAD"])
        if result.returncode or result.stdout.strip() != revision:
            raise RuntimeError("source checkout revision is not available")
    return engine, fixture


def _names(nonce: str) -> dict[str, str]:
    return {
        "network": f"za-phase89-{nonce}",
        "sql": f"sql-phase89-{nonce}",
        "cache": f"cache-phase89-{nonce}",
        "runner": f"runner-phase89-{nonce}",
        "database": f"za_phase89_{nonce}",
        "namespace": f"za:phase89:{nonce}:",
    }


def run_scale(args: argparse.Namespace) -> int:
    root = _root()
    try:
        engine, _ = _check_inputs(args)
        _, free = _storage(engine)
    except RuntimeError as exc:
        return _open(root, args.scale, str(exc), ["docker", "image", "inspect"])
    if args.scale != "smoke":
        return _open(
            root,
            args.scale,
            "smoke admission required before larger scale",
            ["docker", "run"],
        )
    if free < SMOKE_RESERVE_BYTES:
        return _open(
            root,
            args.scale,
            "smoke disk bound",
            ["df", "-Pk"],
            needed_bytes=SMOKE_RESERVE_BYTES,
            free_bytes=free,
            storage_root="docker-managed-storage",
        )
    _write(
        root,
        {
            "status": "PROVISIONED",
            "scale": "smoke",
            "fixture_sha256": hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
            "images": list(IMAGES),
            "free_bytes_before": free,
        },
    )
    outcomes = {
        "main_before": run_source(
            engine=engine,
            root=root,
            branch=args.branch_checkout.resolve(),
            source=args.main_checkout.resolve(),
            revision=MAIN_REVISION,
            label="source-main",
            images=IMAGES,
            names_for=_names,
            write=_write,
        ),
        "branch_after": run_source(
            engine=engine,
            root=root,
            branch=args.branch_checkout.resolve(),
            source=args.branch_checkout.resolve(),
            revision=args.branch_revision,
            label="source-branch",
            images=IMAGES,
            names_for=_names,
            write=_write,
        ),
    }
    _write(
        root,
        {
            "status": "CLEANED",
            "scale": "smoke",
            "outcomes": outcomes,
            "completed_at": datetime.now(UTC).isoformat(),
        },
    )
    print(
        json.dumps(
            {"status": "CLEANED", "scale": "smoke", "outcomes": outcomes},
            sort_keys=True,
        )
    )
    return 0 if all(row["status"] == "MEASURED" for row in outcomes.values()) else 2


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--main-checkout", type=Path, required=True)
    parser.add_argument("--branch-checkout", type=Path, required=True)
    parser.add_argument("--branch-revision", required=True)
    parser.add_argument("--scale", choices=("smoke", "100k", "500k"), default="smoke")
    return run_scale(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
