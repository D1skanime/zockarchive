"""Fixture, disposable-service, and receipt helpers for the ZIP64 harness."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import subprocess  # nosec B404, this manual tool runs fixed local commands.
import tempfile
import time
from contextlib import suppress
from pathlib import Path

CHUNK = 16 * 1024 * 1024
SPARSE_MARKER_BLOCK = 4 * 1024 * 1024
LARGE_SIZE = 4 * 1024 * 1024 * 1024 + 5 * CHUNK
REPO = Path(__file__).resolve().parents[2]


def command(
    args: list[str], *, cwd: Path, env: dict[str, str], timeout: int = 180
) -> str:
    result = subprocess.run(  # nosec B603, callers construct fixed local argv.
        args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout
    )  # nosec B603
    if result.returncode:
        detail = (result.stderr or result.stdout)[-600:].replace("\n", " ")
        for value in env.values():
            if len(value) >= 8:
                detail = detail.replace(value, "[redacted]")
        raise RuntimeError("command failed: " + " ".join(args[:3]) + ": " + detail)
    return result.stdout


def safe_root(value: str) -> Path:
    tmpdir = Path(os.environ.get("TMPDIR", tempfile.gettempdir())).resolve()
    root = Path(value).resolve(strict=False)
    if root.parent != tmpdir or root.exists() or root.is_symlink() or root == REPO:
        raise ValueError("--root must be a fresh direct child of $TMPDIR")
    forbidden = ("nas", "library", "romm", "zockarchive")
    if any(part.lower() in forbidden for part in root.parts[:-1]):
        raise ValueError("--root must not select a repository, NAS, or library")
    return root


def nonzero_file(path: Path, size: int, salt: int = 0) -> None:
    if size >= LARGE_SIZE:
        with path.open("wb") as output:
            output.truncate(size)
            for offset in range(0, size, SPARSE_MARKER_BLOCK):
                marker = hashlib.sha256(f"{salt}:{offset}".encode()).digest() * 128
                output.seek(offset)
                output.write(marker[: min(len(marker), size - offset)])
        print("fixture-sparse-markers-written", flush=True)
        return
    block = bytes(((index + salt) % 255) + 1 for index in range(CHUNK))
    with path.open("wb") as output:
        remaining = size
        while remaining:
            part = block[: min(remaining, len(block))]
            output.write(part)
            remaining -= len(part)


def digest_tree(root: Path) -> list[dict[str, int | str]]:
    inventory: list[dict[str, int | str]] = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        digest = hashlib.sha256()
        with path.open("rb") as source:
            while data := source.read(CHUNK):
                digest.update(data)
        inventory.append(
            {
                "relative_path": path.relative_to(root).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": digest.hexdigest(),
            }
        )
    return inventory


def write_fixture(root: Path) -> tuple[Path, list[dict[str, int | str]]]:
    source = root / "library" / "PS3" / "SyntheticPS3"
    (source / "PS3_GAME" / "USRDIR" / "nested").mkdir(parents=True)
    nonzero_file(source / "PS3_DISC.SFB", 255, 7)
    for index in range(48):
        nonzero_file(
            source / "PS3_GAME" / "USRDIR" / "nested" / f"small-{index:02}.bin",
            257 + index,
            index,
        )
    nonzero_file(source / "PS3_GAME" / "USRDIR" / "large-nonzero.bin", LARGE_SIZE)
    return source, digest_tree(source)


def cache_inventory(cache_roots: dict[str, Path]) -> dict[str, dict[str, int]]:
    return {
        role: {
            "file_count": len(
                files := [path for path in directory.rglob("*") if path.is_file()]
            ),
            "bytes": sum(path.stat().st_size for path in files),
        }
        for role, directory in cache_roots.items()
    }


def prepare_cache_roots(root: Path) -> dict[str, Path]:
    cache_roots = {
        "app_zip_cache": root / "cache" / "zips",
        "app_upload_tmp": root / "resources" / "tmp" / "uploads",
    }
    for directory in cache_roots.values():
        directory.mkdir(parents=True)
    return cache_roots


def assert_no_retained_archive(cache_state: dict[str, dict[str, int]]) -> None:
    if any(values["file_count"] or values["bytes"] for values in cache_state.values()):
        raise RuntimeError("protocol-retained-archive-cache")


def receipt_detail(value: Exception, root: Path) -> str:
    detail = str(value).replace(str(root), "[root]")
    detail = re.sub(r"/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", "[path]", detail)
    detail = re.sub(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", "[id]", detail)
    return detail[:120] or "no-detail"


def startup_diagnostic(log: str) -> str:
    lowered = log.lower()
    imported_name = re.search(r"cannot import name '([A-Za-z_][A-Za-z0-9_]*)'", log)
    if imported_name:
        return "import-" + imported_name.group(1).lower()
    for marker, category in (
        ("modulenotfounderror", "import"),
        ("partially initialized", "import"),
        ("config", "configuration"),
        ("permission denied", "permission"),
        ("no such file", "filesystem"),
        ("connection refused", "connection"),
        ("trace_entry", "trace"),
    ):
        if marker in lowered:
            return category
    return "startup"


def compose_file(root: Path, nonce: str) -> None:
    (root / "compose.yaml").write_text(
        "services:\n  mariadb:\n    image: mariadb:10.11\n    environment:\n"
        f"      MARIADB_DATABASE: za56_{nonce}\n      MARIADB_USER: za56\n      MARIADB_PASSWORD: {nonce}\n      MARIADB_ROOT_PASSWORD: {nonce}\n"
        "    tmpfs: /var/lib/mysql\n    ports: ['127.0.0.1::3306']\n  postgres:\n    image: postgres:15\n    environment:\n"
        f"      POSTGRES_DB: za56_{nonce}\n      POSTGRES_USER: za56\n      POSTGRES_PASSWORD: {nonce}\n"
        "    tmpfs: /var/lib/postgresql/data\n    ports: ['127.0.0.1::5432']\n  redis:\n    image: redis:7-alpine\n"
        f"    command: ['redis-server', '--requirepass', '{nonce}']\n    ports: ['127.0.0.1::6379']\n",
        encoding="utf-8",
    )


def compose_base(root: Path, project: str) -> list[str]:
    return [
        "docker",
        "compose",
        "--env-file",
        "/dev/null",
        "-p",
        project,
        "-f",
        str(root / "compose.yaml"),
    ]


def port(
    root: Path, project: str, service: str, internal: int, env: dict[str, str]
) -> str:
    value = command(
        compose_base(root, project) + ["port", service, str(internal)],
        cwd=REPO,
        env=env,
    ).strip()
    return value.rsplit(":", 1)[1]


def base_env() -> dict[str, str]:
    return {
        key: os.environ[key]
        for key in (
            "PATH",
            "HOME",
            "DOCKER_HOST",
            "DOCKER_CONTEXT",
            "DOCKER_CONFIG",
            "XDG_RUNTIME_DIR",
        )
        if key in os.environ
    }


def app_env(root: Path, nonce: str, db_port: str, redis_port: str) -> dict[str, str]:
    env = base_env()
    env.update(
        {
            "ROMM_DB_DRIVER": "mariadb",
            "DB_HOST": "127.0.0.1",
            "DB_PORT": db_port,
            "DB_NAME": "za56_" + nonce,
            "DB_USER": "za56",
            "DB_PASSWD": nonce,
            "ROMM_AUTH_SECRET_KEY": secrets.token_urlsafe(48),
            "ROMM_BASE_PATH": str(root),
            "REDIS_HOST": "127.0.0.1",
            "REDIS_PORT": redis_port,
            "REDIS_PASSWORD": nonce,
            "RESOURCES_BASE_PATH": str(root / "resources"),
            "ENABLE_SCHEDULED_RESCAN": "false",
            "DOWNLOAD_MANIFEST_TRANSFER_MAX_CONCURRENCY": "4",
        }
    )
    return env


def wait_services(root: Path, project: str, nonce: str, env: dict[str, str]) -> None:
    base = compose_base(root, project)
    command(base + ["up", "-d"], cwd=REPO, env=env, timeout=180)
    probes = (
        ("mariadb", "mariadb-admin", "ping", "-uza56", "-p" + nonce),
        ("postgres", "pg_isready", "-U", "za56", "-d", "za56_" + nonce),
        ("redis", "redis-cli", "-a", nonce, "ping"),
    )
    for _ in range(45):
        if all(
            subprocess.run(  # nosec B603, fixed probe argv for this compose project.
                base + ["exec", "-T", *probe], cwd=REPO, env=env, capture_output=True
            ).returncode
            == 0
            for probe in probes
        ):  # nosec B603
            return
        time.sleep(1)
    status = subprocess.run(
        base + ["ps", "--all", "--format", "json"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
    )  # nosec B603
    states = []
    for line in status.stdout.splitlines():
        with suppress(json.JSONDecodeError):
            row = json.loads(line)
            states.append(
                ":".join(
                    str(row.get(key, "unknown"))
                    for key in ("Service", "State", "Health")
                )
            )
    raise RuntimeError(
        "disposable services did not become ready: "
        + (",".join(states) or "no-service-status")
    )


def wait_database_ready(env: dict[str, str], postgres_port: str) -> None:
    query = "from config.config_manager import ConfigManager; from sqlalchemy import create_engine, text; engine=create_engine(ConfigManager.get_db_engine()); connection=engine.connect(); connection.execute(text('SELECT 1')); connection.close(); engine.dispose()"
    redis_ping = "from redis import Redis; import os; Redis(host=os.environ['REDIS_HOST'], port=int(os.environ['REDIS_PORT']), password=os.environ['REDIS_PASSWORD']).ping()"
    checks = (
        ("mariadb", env, query),
        (
            "postgresql",
            env | {"ROMM_DB_DRIVER": "postgresql", "DB_PORT": postgres_port},
            query,
        ),
        ("redis", env, redis_ping),
    )
    for name, check_env, program in checks:
        for attempt in range(45):
            try:
                command(
                    ["uv", "run", "python", "-c", program],
                    cwd=REPO / "backend",
                    env=check_env,
                    timeout=15,
                )
                break
            except RuntimeError:
                if attempt == 44:
                    raise RuntimeError(name + " readiness failed") from None
                time.sleep(1)


def migrations(env: dict[str, str], postgres_port: str, nonce: str) -> dict[str, str]:
    results = {}
    for driver, port_value in (
        ("mariadb", env["DB_PORT"]),
        ("postgresql", postgres_port),
    ):
        dialect_env = env | {"ROMM_DB_DRIVER": driver, "DB_PORT": port_value}
        if driver == "postgresql":
            dialect_env |= {"DB_USER": "za56", "DB_PASSWD": nonce}
        try:
            for attempt in range(5):
                try:
                    command(
                        [
                            "uv",
                            "run",
                            "alembic",
                            "upgrade",
                            "0150_persist_download_manifest_zip_layout",
                        ],
                        cwd=REPO / "backend",
                        env=dialect_env,
                        timeout=300,
                    )
                    break
                except RuntimeError:
                    if attempt == 4:
                        raise
                    time.sleep(2)
            command(
                ["uv", "run", "alembic", "downgrade", "-1"],
                cwd=REPO / "backend",
                env=dialect_env,
                timeout=300,
            )
            command(
                ["uv", "run", "alembic", "upgrade", "heads"],
                cwd=REPO / "backend",
                env=dialect_env,
                timeout=300,
            )
        except RuntimeError as error:
            raise RuntimeError(driver + " migrations failed: " + str(error)) from error
        results[driver] = "fresh-0150-upgrade-downgrade-1-and-heads-upgrade: pass"
    return results
