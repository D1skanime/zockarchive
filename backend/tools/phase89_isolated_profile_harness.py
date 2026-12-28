"""Run a disposable MariaDB/Valkey smoke profile against migrated ZA tables."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess  # nosec B404 - fixed local container command lists
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from phase89_profile_setup import CONFIGURATION_ENVIRONMENT, load_fixture, refuse

MAIN_REVISION = "44262e34b8caf1276f7f41c1001469d564c5172a"
IMAGES = ("mariadb:11.3.2", "valkey/valkey:8", "pgdp-ci:latest")


def _run(command: list[str], *, quiet: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command, text=True, capture_output=quiet, check=False
    )  # nosec B603


def _engine() -> str:
    if not shutil.which("docker"):
        raise RuntimeError("docker unavailable")
    return "docker"


def _docker_storage(engine: str) -> tuple[Path, int]:
    """Check the filesystem that MariaDB's owned writable layer will use."""
    result = _run([engine, "info", "--format", "{{.DockerRootDir}}"])
    if result.returncode or not result.stdout.strip():
        raise RuntimeError("docker storage root is unavailable")
    root = Path(result.stdout.strip())
    return root, shutil.disk_usage(root).free


def _root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="za-phase89-"))
    root.chmod(0o700)
    return root


def _write(root: Path, body: dict[str, Any]) -> Path:
    path = root / "phase89-harness-manifest.json"
    path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.chmod(0o600)
    return path


def _label(command: list[str]) -> str:
    """Keep evidence reproducible without serializing runtime credentials."""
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
    manifest = root / "phase89-harness-manifest.json"
    prior = json.loads(manifest.read_text()) if manifest.exists() else {}
    _write(
        root,
        prior
        | {
            "status": "OPEN",
            "scale": scale,
            "reason": reason,
            "first_blocked_command": _label(command),
            "facts": facts,
            "created_at": datetime.now(UTC).isoformat(),
        },
    )
    return 2


def _check_inputs(args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    if any(os.environ.get(name) for name in CONFIGURATION_ENVIRONMENT):
        refuse("inherited database, cache, or app configuration is not allowed")
    fixture = load_fixture(args.fixture)
    for image in IMAGES:
        if _run([_engine(), "image", "inspect", image]).returncode:
            raise RuntimeError(f"local image unavailable: {image}")
    for checkout, revision in (
        (args.main_checkout, MAIN_REVISION),
        (args.branch_checkout, args.branch_revision),
    ):
        result = _run(["git", "-C", str(checkout), "rev-parse", "HEAD"])
        if result.returncode or result.stdout.strip() != revision:
            raise RuntimeError("source checkout revision is not available")
    return _engine(), fixture


def _names(nonce: str) -> dict[str, str]:
    return {
        "network": f"za-phase89-{nonce}",
        "sql": f"sql-phase89-{nonce}",
        "cache": f"cache-phase89-{nonce}",
        "runner": f"runner-phase89-{nonce}",
        "database": f"za_phase89_{nonce}",
        "namespace": f"za:phase89:{nonce}:",
    }


def _wait(engine: str, sql: str, password: str) -> bool:
    for _ in range(45):
        if (
            _run(
                [
                    engine,
                    "exec",
                    sql,
                    "mariadb-admin",
                    "ping",
                    "-h",
                    "127.0.0.1",
                    "-uroot",
                    f"-p{password}",
                ],
                quiet=True,
            ).returncode
            == 0
        ):
            return True
        time.sleep(1)
    return False


def _storage(engine: str, sql: str, database: str) -> dict[str, int]:
    query = "SELECT COALESCE(SUM(data_length),0), COALESCE(SUM(index_length),0) FROM information_schema.tables WHERE table_schema = DATABASE()"
    result = _run(
        [engine, "exec", sql, "mariadb", "-N", "-B", "-uroot", database, "-e", query]
    )
    values = result.stdout.strip().split("\t") if result.returncode == 0 else ["0", "0"]
    return {"data_bytes": int(values[0]), "index_bytes": int(values[1])}


def _command(
    engine: str,
    names: dict[str, str],
    checkout: Path,
    root: Path,
    password: str,
    scale: str,
) -> list[str]:
    script = [
        "/app/.venv/bin/alembic",
        "-c",
        "/workspace/backend/alembic.ini",
        "upgrade",
        "head",
    ]
    environment = [
        "ROMM_DB_DRIVER=mariadb",
        f"DB_HOST={names['sql']}",
        "DB_PORT=3306",
        "DB_USER=phase89",
        f"DB_PASSWD={password}",
        f"DB_NAME={names['database']}",
        f"REDIS_HOST={names['cache']}",
        "REDIS_PORT=6379",
        "REDIS_DB=0",
        "REDIS_PASSWORD=",
        "ROMM_AUTH_SECRET_KEY=phase89-isolated-only",
        "PYTHON_DOTENV_DISABLED=1",
        "PYTHONPATH=/workspace/backend",
    ]
    command = [engine, "exec", "-w", "/workspace/backend"]
    for value in environment:
        command += ["-e", value]
    command += [names["runner"], *script]
    return command


def _seed_command(
    engine: str, names: dict[str, str], root: Path, password: str, scale: str
) -> list[str]:
    dsn = f"mariadb+mariadbconnector://phase89:{password}@{names['sql']}:3306/{names['database']}"
    return [
        engine,
        "exec",
        "-w",
        "/workspace/backend",
        "-e",
        f"PHASE89_SEED_DSN={dsn}",
        "-e",
        f"PHASE89_SEED_DATABASE={names['database']}",
        names["runner"],
        "/app/.venv/bin/python",
        "/workspace/backend/tools/phase89_profile_seed.py",
        "--fixture",
        "/workspace/backend/tools/phase89_learning_service_profile_fixture.json",
        "--scale",
        scale,
        "--manifest",
        "/evidence/phase89-harness-manifest.json",
    ]


def _cleanup(
    engine: str, names: dict[str, str], root: Path, *, retain_evidence: bool
) -> None:
    manifest = root / "phase89-harness-manifest.json"
    if not manifest.exists() or json.loads(manifest.read_text()).get("nonce") != names[
        "database"
    ].removeprefix("za_phase89_"):
        refuse("cleanup requires an exact active manifest")
    for container in (names["runner"], names["cache"], names["sql"]):
        _run([engine, "rm", "-f", container])
    _run([engine, "network", "rm", names["network"]])
    if retain_evidence:
        manifest.write_text(
            json.dumps(
                json.loads(manifest.read_text()) | {"resources_cleaned": True},
                indent=2,
                sort_keys=True,
            )
            + "\n"
        )
    else:
        shutil.rmtree(root)


def run_scale(args: argparse.Namespace) -> int:
    root = _root()
    try:
        engine, fixture = _check_inputs(args)
    except RuntimeError as exc:
        return _open(root, args.scale, str(exc), ["docker", "image", "inspect"])
    docker_root, free = _docker_storage(engine)
    smoke_bound = 512 * 1024 * 1024
    if args.scale == "smoke" and free < smoke_bound:
        return _open(
            root,
            args.scale,
            "smoke disk bound",
            ["df", "-Pk", str(docker_root)],
            needed_bytes=smoke_bound,
            free_bytes=free,
            storage_root="docker-managed-storage",
        )
    nonce, names, password = (
        secrets.token_hex(12),
        _names(secrets.token_hex(12)),
        secrets.token_urlsafe(24),
    )
    # Keep one nonce across every resource and manifest, never reuse an existing service.
    names = _names(nonce)
    _write(
        root,
        {
            "status": "RUNNING",
            "nonce": nonce,
            "database": names["database"],
            "network": names["network"],
            "scale": args.scale,
            "fixture_sha256": hashlib.sha256(args.fixture.read_bytes()).hexdigest(),
            "created_at": datetime.now(UTC).isoformat(),
        },
    )
    try:
        for command in (
            [engine, "network", "create", names["network"]],
            [
                engine,
                "run",
                "-d",
                "--name",
                names["sql"],
                "--network",
                names["network"],
                "-e",
                f"MARIADB_DATABASE={names['database']}",
                "-e",
                "MARIADB_USER=phase89",
                "-e",
                f"MARIADB_PASSWORD={password}",
                "-e",
                f"MARIADB_ROOT_PASSWORD={password}",
                "mariadb:11.3.2",
            ],
            [
                engine,
                "run",
                "-d",
                "--name",
                names["cache"],
                "--network",
                names["network"],
                "valkey/valkey:8",
            ],
        ):
            if _run(command).returncode:
                return _open(
                    root, args.scale, "owned service provisioning failed", command
                )
        if not _wait(engine, names["sql"], password):
            return _open(
                root,
                args.scale,
                "owned MariaDB readiness failed",
                [engine, "exec", names["sql"], "mariadb-admin", "ping"],
            )
        runner = [
            engine,
            "run",
            "-d",
            "--name",
            names["runner"],
            "--network",
            names["network"],
            "-v",
            f"{args.branch_checkout.resolve()}:/workspace:ro",
            "-v",
            f"{root}:/evidence",
            "pgdp-ci:latest",
            "sleep",
            "infinity",
        ]
        if _run(runner).returncode:
            return _open(root, args.scale, "owned profile runner failed", runner)
        migration = _command(
            engine, names, args.branch_checkout, root, password, args.scale
        )
        migration_result = _run(migration)
        if migration_result.returncode:
            return _open(
                root,
                args.scale,
                "migration failed",
                migration,
                exit_code=migration_result.returncode,
            )
        seeded = _run(_seed_command(engine, names, root, password, args.scale))
        if seeded.returncode:
            return _open(
                root,
                args.scale,
                "real-table seed failed",
                _seed_command(engine, names, root, password, args.scale),
                exit_code=seeded.returncode,
            )
        proof = json.loads(seeded.stdout)
        storage = _storage(engine, names["sql"], names["database"])
        report = {
            "status": "COMPLETED",
            "scale": args.scale,
            "target_volume": fixture["scales"][args.scale],
            "materialized": proof,
            "storage": storage,
            "free_bytes": free,
            "query_paths": [
                "metadata_learning_links",
                "metadata_learning_candidates",
                "metadata_catalog_community_evidence",
            ],
            "cleanup": "completed",
        }
        (root / "phase89-smoke-report.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n"
        )
        print(
            json.dumps(
                {"status": "COMPLETED", "scale": args.scale, "storage": storage},
                sort_keys=True,
            )
        )
        return 0
    finally:
        if (root / "phase89-harness-manifest.json").exists():
            _cleanup(engine, names, root, retain_evidence=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--main-checkout", type=Path, required=True)
    parser.add_argument("--branch-checkout", type=Path, required=True)
    parser.add_argument("--branch-revision", required=True)
    parser.add_argument("--scale", choices=("smoke", "100k", "500k"), default="smoke")
    args = parser.parse_args()
    return run_scale(args)


if __name__ == "__main__":
    raise SystemExit(main())
