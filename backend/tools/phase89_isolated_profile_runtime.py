"""Owned disposable-service lifecycle for the Phase 89 smoke harness."""

from __future__ import annotations

import json
import re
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
    nonce, password = secrets.token_hex(12), secrets.token_hex(32)
    application_secret = secrets.token_hex(32)
    application_secret_env = "PHASE89_" + "APP_SECRET"
    names = names_for(nonce)
    write(
        root,
        {
            "status": "PROVISIONED",
            "source": label,
            "nonce": nonce,
            "database": names["database"],
        },
    )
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
                "application": {"auth_secret_env": application_secret_env},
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

    def failed(
        stage: str, result: subprocess.CompletedProcess[str], reason: str
    ) -> dict[str, str]:
        excerpt = " ".join(result.stderr.strip().splitlines()[-5:])[-800:]
        for value in (password, application_secret):
            excerpt = excerpt.replace(value, "<redacted>")
        excerpt = re.sub(r"://[^\s@]+@", "://<redacted>@", excerpt)
        return {
            "status": "OPEN",
            "reason": reason,
            "first_failed_stage": stage,
            "stderr_excerpt": excerpt or "stderr unavailable",
        }

    def execute(
        command: list[str], *, stage: str, workdir: str
    ) -> subprocess.CompletedProcess[str]:
        environment = [
            "-e",
            f"PHASE89_DB_PASSWORD={password}",
            "-e",
            f"PHASE89_CACHE_PASSWORD={password}",
            "-e",
            "TMPDIR=/evidence",
            "-e",
            "PYTHON_DOTENV_DISABLED=1",
        ]
        if stage in {"migration", "seed"}:
            environment.extend(
                [
                    "-e",
                    f"ROMM_AUTH_SECRET_KEY={application_secret}",
                    "-e",
                    "ROMM_DB_DRIVER=mariadb",
                    "-e",
                    f"DB_HOST={names['sql']}",
                    "-e",
                    "DB_PORT=3306",
                    "-e",
                    f"DB_NAME={names['database']}",
                    "-e",
                    "DB_USER=phase89",
                    "-e",
                    f"DB_PASSWD={password}",
                    "-e",
                    f"REDIS_HOST={names['cache']}",
                    "-e",
                    "REDIS_PORT=6379",
                    "-e",
                    "REDIS_DB=0",
                    "-e",
                    f"REDIS_PASSWORD={password}",
                    "-e",
                    f"PHASE89_SEED_DATABASE={names['database']}",
                    "-e",
                    (
                        "PHASE89_SEED_DSN=mariadb+mariadbconnector://phase89:"
                        f"{password}@{names['sql']}:3306/{names['database']}"
                    ),
                ]
            )
        if stage == "profiler":
            environment.extend(
                [
                    "-e",
                    "PHASE89_ISOLATION_MARKER=phase89-isolated-service-profile",
                    "-e",
                    f"PHASE89_ISOLATED_SOURCE_REVISION={revision}",
                    "-e",
                    f"{application_secret_env}={application_secret}",
                ]
            )
        return run(
            [
                engine,
                "exec",
                *environment,
                "-w",
                workdir,
                names["runner"],
                *command,
            ]
        )

    commands = (
        [engine, "network", "create", "--internal", names["network"]],
        [
            engine,
            "run",
            "-d",
            "--name",
            names["sql"],
            "--network",
            names["network"],
            "--tmpfs",
            "/var/lib/mysql:rw,nosuid,nodev,size=268435456",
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
            f"{branch}:/harness-source:ro",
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
            else:
                migration = execute(
                    [
                        "/app/.venv/bin/alembic",
                        "-c",
                        f"/{label}/backend/alembic.ini",
                        "upgrade",
                        "head",
                    ],
                    stage="migration",
                    workdir=f"/{label}/backend",
                )
                if migration.returncode:
                    outcome = failed("migration", migration, "migration failed")
                else:
                    seeded = execute(
                        [
                            "/app/.venv/bin/python",
                            "/harness-source/backend/tools/phase89_profile_seed.py",
                            "--fixture",
                            "/harness-source/backend/tools/phase89_learning_service_profile_fixture.json",
                            "--scale",
                            "smoke",
                            "--manifest",
                            "/evidence/phase89-harness-manifest.json",
                        ],
                        stage="seed",
                        workdir="/harness-source/backend",
                    )
                    if seeded.returncode:
                        outcome = failed("seed", seeded, "real-table seed failed")
                    else:
                        write(root, {"status": "SEEDED", "source": label})
                        report = root / label / "phase89-learning-service-profile.json"
                        profiler = execute(
                            [
                                "/app/.venv/bin/python",
                                "/harness-source/backend/tools/phase89_learning_service_profile.py",
                                "--fixture",
                                "/harness-source/backend/tools/phase89_learning_service_profile_fixture.json",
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
                            ],
                            stage="profiler",
                            workdir="/harness-source/backend",
                        )
                        if profiler.returncode or not report.is_file():
                            outcome = failed("profiler", profiler, "profiler failed")
                        else:
                            report_data = json.loads(report.read_text())
                            decisions = report_data.get("observed_decisions", {})
                            has_hit = any(
                                item.get("target_present") is True
                                for item in decisions.values()
                                if isinstance(item, dict)
                            )
                            has_miss = any(
                                item.get("target_present") is False
                                for item in decisions.values()
                                if isinstance(item, dict)
                            )
                            cases_satisfied = bool(decisions) and all(
                                item.get("contract_satisfied") is True
                                for item in decisions.values()
                                if isinstance(item, dict)
                            )
                            storage = run(
                                [
                                    engine,
                                    "exec",
                                    names["sql"],
                                    "mariadb",
                                    "-N",
                                    "-B",
                                    "-uroot",
                                    f"-p{password}",
                                    names["database"],
                                    "-e",
                                    "SELECT COALESCE(SUM(data_length),0), COALESCE(SUM(index_length),0) FROM information_schema.tables WHERE table_schema = DATABASE()",
                                ]
                            )
                            values = storage.stdout.strip().split("\t")
                            if (
                                storage.returncode
                                or len(values) != 2
                                or not all(item.isdigit() for item in values)
                            ):
                                outcome = failed(
                                    "storage", storage, "storage observation failed"
                                )
                            elif not (has_hit and has_miss and cases_satisfied):
                                outcome = {
                                    "status": "OPEN",
                                    "reason": "profiler case contract is not satisfied",
                                    "first_failed_stage": "profiler-observation",
                                    "observed_decisions": decisions,
                                }
                            else:
                                outcome = {
                                    "status": "MEASURED",
                                    "source_revision": revision,
                                    "storage": {
                                        "data_bytes": int(values[0]),
                                        "index_bytes": int(values[1]),
                                    },
                                    "report": report.name,
                                    "observed_decisions": decisions,
                                }
    finally:
        for container in (names["runner"], names["cache"], names["sql"]):
            run([engine, "rm", "-f", "-v", container])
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
