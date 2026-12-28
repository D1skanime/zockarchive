"""Owned disposable-service lifecycle for the Phase 89 smoke harness."""

from __future__ import annotations

import json
import secrets
import subprocess  # nosec B404 - fixed local Docker commands only
import time
from pathlib import Path
from typing import Any, Callable


def run_source(
    *,
    engine: str,
    root: Path,
    branch: Path,
    source: Path,
    revision: str,
    label: str,
    images: tuple[str, str, str],
    names_for: Callable[[str], dict[str, str]],
    write: Callable[[Path, dict[str, Any]], None],
) -> dict[str, Any]:
    """Provision, measure, and verify cleanup for one fresh source row."""
    nonce, password = secrets.token_hex(12), secrets.token_urlsafe(24)
    names = names_for(nonce)
    write(root, {"status": "PROVISIONED", "source": label, "nonce": nonce})
    config = root / "service-config.json"
    config.write_text(
        json.dumps(
            {
                "isolation_marker": "phase89-isolated-service-profile",
                "frozen_local_provider": True,
                "harness_id": nonce,
                "database": {
                    "driver": "mariadb",
                    "host": names["sql"],
                    "port": 3306,
                    "name": names["database"],
                    "user": "phase89",
                    "password_env": "PHASE89_" + "DB_PASSWORD",
                },
                "cache": {
                    "host": names["cache"],
                    "port": 6379,
                    "database": 0,
                    "namespace": names["namespace"],
                    "password_env": "PHASE89_" + "CACHE_PASSWORD",
                },
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    config.chmod(0o600)

    def run(command: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command, text=True, capture_output=True, check=False
        )  # nosec B603

    def execute(command: list[str]) -> subprocess.CompletedProcess[str]:
        return run(
            [
                engine,
                "exec",
                "-e",
                f"PHASE89_{'DB_PASSWORD'}={password}",
                "-e",
                f"PHASE89_{'CACHE_PASSWORD'}={password}",
                "-e",
                "TMPDIR=/evidence",
                "-w",
                "/source-branch/backend",
                names["runner"],
                *command,
            ]
        )

    commands = (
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
            images[0],
        ],
        [
            engine,
            "run",
            "-d",
            "--name",
            names["cache"],
            "--network",
            names["network"],
            images[1],
            "valkey-server",
            "--requirepass",
            password,
        ],
        [
            engine,
            "run",
            "-d",
            "--name",
            names["runner"],
            "--network",
            names["network"],
            "-v",
            f"{root}:/evidence",
            "-v",
            f"{branch}:/source-branch:ro",
            "-v",
            f"{source}:/{label}:ro",
            images[2],
            "sleep",
            "infinity",
        ],
    )
    outcome: dict[str, Any] = {"status": "OPEN", "reason": "unstarted"}
    try:
        for command in commands:
            if run(command).returncode:
                outcome = {
                    "status": "OPEN",
                    "reason": "owned service provisioning failed",
                }
                break
        else:
            ready = False
            for _ in range(45):
                if (
                    run(
                        [
                            engine,
                            "exec",
                            names["sql"],
                            "mariadb-admin",
                            "ping",
                            "-h",
                            "127.0.0.1",
                            "-uroot",
                            f"-p{password}",
                        ]
                    ).returncode
                    == 0
                ):
                    ready = True
                    break
                time.sleep(1)
            if not ready:
                outcome = {"status": "OPEN", "reason": "owned MariaDB readiness failed"}
            elif execute(
                [
                    "/app/.venv/bin/alembic",
                    "-c",
                    "/source-branch/backend/alembic.ini",
                    "upgrade",
                    "head",
                ]
            ).returncode:
                outcome = {"status": "OPEN", "reason": "migration failed"}
            else:
                write(
                    root,
                    {
                        "status": "RUNNING",
                        "source": label,
                        "nonce": nonce,
                        "database": names["database"],
                    },
                )
                seeded = execute(
                    [
                        "/app/.venv/bin/python",
                        "/source-branch/backend/tools/phase89_profile_seed.py",
                        "--fixture",
                        "/source-branch/backend/tools/phase89_learning_service_profile_fixture.json",
                        "--scale",
                        "smoke",
                        "--manifest",
                        "/evidence/phase89-harness-manifest.json",
                    ]
                )
                if seeded.returncode:
                    outcome = {"status": "OPEN", "reason": "real-table seed failed"}
                else:
                    write(root, {"status": "SEEDED", "source": label})
                    report = root / label / "phase89-learning-service-profile.json"
                    profiler = execute(
                        [
                            "/app/.venv/bin/python",
                            "/source-branch/backend/tools/phase89_learning_service_profile.py",
                            "--fixture",
                            "/source-branch/backend/tools/phase89_learning_service_profile_fixture.json",
                            "--service-config",
                            "/evidence/service-config.json",
                            "--source-checkout",
                            f"/{label}",
                            "--source-revision",
                            revision,
                            "--output-dir",
                            f"/evidence/{label}",
                            "--scale",
                            "smoke",
                        ]
                    )
                    if profiler.returncode or not report.is_file():
                        outcome = {"status": "OPEN", "reason": "profiler failed"}
                    else:
                        query = "SELECT COALESCE(SUM(data_length),0), COALESCE(SUM(index_length),0) FROM information_schema.tables WHERE table_schema = DATABASE()"
                        storage = run(
                            [
                                engine,
                                "exec",
                                names["sql"],
                                "mariadb",
                                "-N",
                                "-B",
                                "-uroot",
                                names["database"],
                                "-e",
                                query,
                            ]
                        )
                        values = storage.stdout.strip().split("\t")
                        sizes = (
                            {
                                "data_bytes": int(values[0]),
                                "index_bytes": int(values[1]),
                            }
                            if storage.returncode == 0
                            and len(values) == 2
                            and all(item.isdigit() for item in values)
                            else None
                        )
                        outcome = {
                            "status": "MEASURED",
                            "source_revision": revision,
                            "storage": sizes,
                            "report": report.name,
                            "observed_decisions": json.loads(report.read_text()).get(
                                "observed_decisions", {}
                            ),
                        }
    finally:
        for container in (names["runner"], names["cache"], names["sql"]):
            run([engine, "rm", "-f", container])
        run([engine, "network", "rm", names["network"]])
        clean = all(
            run([engine, "container", "inspect", container]).returncode
            for container in (names["runner"], names["cache"], names["sql"])
        ) and bool(run([engine, "network", "inspect", names["network"]]).returncode)
        write(
            root,
            {
                "status": "CLEANED" if clean else "OPEN",
                "cleanup": "confirmed_absent" if clean else "unconfirmed",
                "source": label,
            },
        )
    return outcome | {"cleanup": "confirmed_absent" if clean else "unconfirmed"}
