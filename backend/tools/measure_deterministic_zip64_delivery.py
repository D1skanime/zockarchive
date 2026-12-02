#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess  # nosec B404, this manual tool uses explicit local argv.
import tempfile
import time
import uuid
import zipfile
from contextlib import suppress
from pathlib import Path
from typing import TypedDict, cast

from deterministic_zip64_d11_observations import observe

CHUNK = 16 * 1024 * 1024
SPARSE_MARKER_BLOCK = 4 * 1024 * 1024
LARGE_SIZE = 4 * 1024 * 1024 * 1024 + 5 * CHUNK
REPO = Path(__file__).resolve().parents[2]


class IfRangeInitialReceipt(TypedDict):
    status: int
    accept_ranges_bytes: bool
    etag_present: bool
    content_range_present: bool
    requested_bytes_received: bool


class IfRangeMatchReceipt(TypedDict):
    sent: bool
    status: int | None
    content_range_present: bool
    etag_matches_initial: bool
    requested_bytes_received: bool


class IfRangeDiagnosticReceipt(TypedDict):
    initial: IfRangeInitialReceipt
    match: IfRangeMatchReceipt


def command(
    args: list[str], *, cwd: Path, env: dict[str, str], timeout: int = 180
) -> str:
    result = subprocess.run(  # nosec B603, callers construct fixed local argv.
        args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout
    )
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
    digest = hashlib.sha256()
    with path.open("wb") as output:
        remaining = size
        next_progress = size - 512 * 1024 * 1024
        while remaining:
            part = block[: min(remaining, len(block))]
            output.write(part)
            remaining -= len(part)
            if remaining <= next_progress and size >= LARGE_SIZE:
                print("fixture-write-progress", flush=True)
                next_progress -= 512 * 1024 * 1024
    with path.open("rb") as source:
        while data := source.read(CHUNK):
            if b"\0" in data:
                raise RuntimeError("synthetic source contains a zero byte")
            digest.update(data)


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


def cache_inventory(cache_roots: dict[str, Path]) -> dict[str, dict[str, int]]:
    """Return redacted totals for the disposable cache locations owned by this run."""
    inventory: dict[str, dict[str, int]] = {}
    for role, directory in cache_roots.items():
        files = [path for path in directory.rglob("*") if path.is_file()]
        inventory[role] = {
            "file_count": len(files),
            "bytes": sum(path.stat().st_size for path in files),
        }
    return inventory


def prepare_cache_roots(root: Path) -> dict[str, Path]:
    """Create only application-owned locations inspected by this run."""
    cache_roots = {
        "app_zip_cache": root / "cache" / "zips",
        "app_upload_tmp": root / "resources" / "tmp" / "uploads",
    }
    for directory in cache_roots.values():
        directory.mkdir(parents=True)
    return cache_roots


def assert_no_retained_archive(cache_state: dict[str, dict[str, int]]) -> None:
    """Reject cached output, because the attachment service must remain streaming-only."""
    if any(values["file_count"] or values["bytes"] for values in cache_state.values()):
        raise RuntimeError("protocol-retained-archive-cache")


def receipt_detail(value: Exception, root: Path) -> str:
    detail = str(value).replace(str(root), "[root]")
    detail = re.sub(r"/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", "[path]", detail)
    detail = re.sub(r"\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", "[id]", detail)
    return detail[:120] or "no-detail"


def startup_diagnostic(log: str) -> str:
    """Reduce fixture-local ASGI logs to a receipt-safe startup category."""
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


def compose_file(root: Path, nonce: str) -> None:
    path = root / "compose.yaml"
    path.write_text(
        "services:\n"
        "  mariadb:\n    image: mariadb:10.11\n    environment:\n"
        f"      MARIADB_DATABASE: za56_{nonce}\n      MARIADB_USER: za56\n      MARIADB_PASSWORD: {nonce}\n      MARIADB_ROOT_PASSWORD: {nonce}\n"
        "    tmpfs: /var/lib/mysql\n"
        "    ports: ['127.0.0.1::3306']\n"
        "  postgres:\n    image: postgres:15\n    environment:\n"
        f"      POSTGRES_DB: za56_{nonce}\n      POSTGRES_USER: za56\n      POSTGRES_PASSWORD: {nonce}\n"
        "    tmpfs: /var/lib/postgresql/data\n"
        "    ports: ['127.0.0.1::5432']\n"
        "  redis:\n    image: redis:7-alpine\n"
        f"    command: ['redis-server', '--requirepass', '{nonce}']\n    ports: ['127.0.0.1::6379']\n",
        encoding="utf-8",
    )


def port(
    root: Path, project: str, service: str, internal: int, env: dict[str, str]
) -> str:
    value = command(
        [
            "docker",
            "compose",
            "--env-file",
            "/dev/null",
            "-p",
            project,
            "-f",
            str(root / "compose.yaml"),
            "port",
            service,
            str(internal),
        ],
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
    base = [
        "docker",
        "compose",
        "--env-file",
        "/dev/null",
        "-p",
        project,
        "-f",
        str(root / "compose.yaml"),
    ]
    command(base + ["up", "-d"], cwd=REPO, env=env, timeout=180)
    probes = (
        ("mariadb", "mariadb-admin", "ping", "-uza56", "-p" + nonce),
        ("postgres", "pg_isready", "-U", "za56", "-d", "za56_" + nonce),
        ("redis", "redis-cli", "-a", nonce, "ping"),
    )
    for _ in range(45):
        if all(
            subprocess.run(  # nosec B603, fixed probe argv against this compose project.
                base + ["exec", "-T", *probe], cwd=REPO, env=env, capture_output=True
            ).returncode
            == 0
            for probe in probes
        ):
            return
        time.sleep(1)
    status_result = subprocess.run(  # nosec B603, fixed local compose argv.
        base + ["ps", "--all", "--format", "json"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
    )
    states: list[str] = []
    for line in status_result.stdout.splitlines():
        with suppress(json.JSONDecodeError):
            row = json.loads(line)
            states.append(
                ":".join(
                    str(row.get(key, "unknown"))
                    for key in ("Service", "State", "Health")
                )
            )
    detail = ",".join(states) if states else "no-service-status"
    logs = subprocess.run(  # nosec B603, fixed local compose argv.
        base + ["logs", "--no-color", "--tail", "20", "mariadb", "postgres"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
    ).stdout.lower()
    error_class = "unknown"
    for marker, category in (
        ("permission denied", "permission"),
        ("no space left", "disk"),
        ("cannot allocate memory", "memory"),
        ("out of memory", "memory"),
        ("invalid", "configuration"),
        ("database files are incompatible", "database"),
        ("fatal", "startup"),
    ):
        if marker in logs:
            error_class = category
            break
    raise RuntimeError(
        "disposable services did not become ready: " + detail + ":" + error_class
    )


def wait_database_ready(env: dict[str, str], postgres_port: str) -> None:
    query = (
        "from config.config_manager import ConfigManager; "
        "from sqlalchemy import create_engine, text; "
        "engine=create_engine(ConfigManager.get_db_engine()); "
        "connection=engine.connect(); connection.execute(text('SELECT 1')); "
        "connection.close(); engine.dispose()"
    )
    redis_ping = (
        "from redis import Redis; import os; "
        "Redis(host=os.environ['REDIS_HOST'], port=int(os.environ['REDIS_PORT']), "
        "password=os.environ['REDIS_PASSWORD']).ping()"
    )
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
            operation = "targeted-upgrade"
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
            operation = "downgrade"
            command(
                [
                    "uv",
                    "run",
                    "alembic",
                    "downgrade",
                    "-1",
                ],
                cwd=REPO / "backend",
                env=dialect_env,
                timeout=300,
            )
            operation = "heads-upgrade"
            command(
                ["uv", "run", "alembic", "upgrade", "heads"],
                cwd=REPO / "backend",
                env=dialect_env,
                timeout=300,
            )
        except RuntimeError as error:
            raise RuntimeError(
                driver + " " + operation + " failed: " + str(error)
            ) from error
        results[driver] = "fresh-0150-upgrade-downgrade-1-and-heads-upgrade: pass"
    return results


def seed_script(
    source: Path, inventory: list[dict[str, int | str]], password: str
) -> str:
    payload = json.dumps(inventory)
    return f"""import json, os, secrets
from passlib.context import CryptContext
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session
# Register the complete ORM graph without coupling provisioning to ASGI,
# routers or filesystem-handler startup.
import models.rom
import models.assets
import models.catalog_lifecycle
import models.client_token
import models.collection
import models.device
import models.device_save_sync
import models.download_archive_set
import models.download_manifest
import models.download_transfer
import models.firmware
import models.mapping_preview
import models.music
import models.owned_media_cleanup
import models.pc_automation
import models.pc_component_owned_media_placement
import models.permission
import models.platform
import models.play_session
import models.rom_version_transition
import models.save_backup
import models.scan_collection
import models.scan_inventory
import models.scan_operation
import models.setup_folder_exclusion
import models.storage
import models.sync_session
import models.user
from models.platform import Platform
from models.rom import Rom, RomComponent, RomComponentKind, RomComponentManifestMember
from models.storage import PlatformStorageMapping, StorageRoot
from models.user import Role, User
print("seed-imports-ready", flush=True)
inventory=json.loads({payload!r})
print("seed-inventory-ready", flush=True)
engine=create_engine(URL.create("mariadb+mariadbconnector", username=os.environ["DB_USER"], password=os.environ["DB_PASSWD"], host=os.environ["DB_HOST"], port=int(os.environ["DB_PORT"]), database=os.environ["DB_NAME"]))
print("seed-engine-ready", flush=True)
with Session(engine) as session, session.begin():
 print("seed-transaction-ready", flush=True)
 user=User(username="phase56",email="phase56@example.invalid",hashed_password=CryptContext(schemes=["bcrypt"]).hash({password!r}),role=Role.ADMIN)
 print("seed-user-ready", flush=True)
 platform=Platform(name="Synthetic PS3",slug="synthetic-ps3",fs_slug="PS3")
 print("seed-platform-ready", flush=True)
 root=StorageRoot(name="Phase56",container_path={str(source.parent.parent)!r},mode="external_read_only")
 print("seed-root-ready", flush=True)
 session.add_all([user,platform,root]); session.flush()
 print("seed-principals-ready", flush=True)
 session.add(PlatformStorageMapping(platform_id=platform.id,storage_root_id=root.id,relative_path="PS3",active=True))
 print("seed-mapping-ready", flush=True)
 rom=Rom(platform_id=platform.id,fs_name="SyntheticPS3",fs_name_no_tags="SyntheticPS3",fs_name_no_ext="SyntheticPS3",fs_extension="",fs_path="PS3",fs_size_bytes=sum(row["size_bytes"] for row in inventory),incarnation_token=secrets.token_hex(16),name="Synthetic PS3")
 session.add(rom); session.flush()
 print("seed-rom-ready", flush=True)
 component=RomComponent(rom_id=rom.id,relative_path="folder-download",kind=RomComponentKind.FOLDER,manifest_members=[RomComponentManifestMember(relative_path=row["relative_path"],size_bytes=row["size_bytes"],sha256=row["sha256"],missing_from_fs=False) for row in inventory])
 print("seed-component-built", flush=True)
 session.add(component)
 session.flush(); print("seed-component-ready", flush=True); print(rom.id)
engine.dispose()
"""


def provision_rom(
    source: Path,
    inventory: list[dict[str, int | str]],
    password: str,
    env: dict[str, str],
) -> str:
    """Run the disposable seed and retain only its exception class on failure."""
    result = subprocess.run(  # nosec B603 B607, fixed local Python argv.
        ["uv", "run", "python", "-c", seed_script(source, inventory, password)],
        cwd=REPO / "backend",
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        error_output = result.stderr + "\n" + result.stdout
        classes = re.findall(
            r"^(?:[A-Za-z_][A-Za-z0-9_]*\.)*([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)):",
            error_output,
            re.MULTILINE,
        )
        error_class = classes[-1] if classes else "exit-" + str(result.returncode)
        markers = re.findall(r"seed-[a-z-]+", result.stdout)
        import_name = re.search(
            r"cannot import name '([A-Za-z_][A-Za-z0-9_]*)'", error_output
        )
        suffix = "-" + import_name.group(1) if import_name else ""
        stage = "-after-" + markers[-1] if markers else ""
        raise RuntimeError("isolated provisioning " + error_class + suffix + stage)
    return result.stdout.strip().splitlines()[-1]


def trace_bootstrap(root: Path) -> tuple[Path, Path, Path]:
    """Create the fixture-local ASGI factory that installs the lease trace."""
    trace_dir = root / "trace"
    trace_dir.mkdir()
    marker = trace_dir / "enabled"
    marker.touch()
    trace_path = trace_dir / "source-reads.jsonl"
    trace_path.touch()
    factory_marker = trace_dir / "factory-installed.json"
    (trace_dir / "trace_entry.py").write_text(
        "import json, os, sys, threading\n"
        "from pathlib import Path\n"
        "def create_app():\n"
        " import handler.metadata\n"
        " from main import app\n"
        " from handler.filesystem import download_manifest_transfer as transfer\n"
        " from handler.filesystem.roms_handler import _download_manifest_transfer_limiter\n"
        " marker=Path(os.environ['ZA_D11_TRACE_MARKER']); output=Path(os.environ['ZA_D11_TRACE_FILE'])\n"
        " installed=Path(os.environ['ZA_D11_FACTORY_MARKER'])\n"
        " old_read_block=transfer._read_verified_archive_block\n"
        " def record(start, length):\n"
        "  with output.open('a', encoding='utf-8') as stream: stream.write(json.dumps({'start':start,'length':length})+'\\n')\n"
        " def traced_read_block(open_source, rom, member, block):\n"
        "  data=old_read_block(open_source, rom, member, block)\n"
        "  if marker.exists(): record(block.ordinal * transfer.DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES, len(data))\n"
        "  return data\n"
        " transfer._read_verified_archive_block=traced_read_block\n"
        " installed.write_text(json.dumps({'installed':True,'transfer_limit':_download_manifest_transfer_limiter.max_concurrency})+'\\n', encoding='utf-8')\n"
        " return app\n",
        encoding="utf-8",
    )
    return marker, trace_path, factory_marker


def start_api(
    root: Path,
    env: dict[str, str],
    trace_marker: Path,
    trace_path: Path,
    factory_marker: Path,
) -> subprocess.Popen[str]:
    port_value = "48156"
    log_path = root / "api-startup.log"
    log = log_path.open("w", encoding="utf-8")
    # trunk-ignore(bandit/B603): Fixed local uvicorn argv, never shell-expanded.
    process = subprocess.Popen(  # nosec B603,B607, fixed local uvicorn argv.
        [
            "uv",
            "run",
            "uvicorn",
            "trace_entry:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            port_value,
        ],
        cwd=REPO / "backend",
        env=env
        | {
            "PYTHONPATH": str(trace_marker.parent)
            + os.pathsep
            + env.get("PYTHONPATH", ""),
            "ZA_D11_TRACE_MARKER": str(trace_marker),
            "ZA_D11_TRACE_FILE": str(trace_path),
            "ZA_D11_FACTORY_MARKER": str(factory_marker),
        },
        stdout=log,
        stderr=subprocess.STDOUT,
        text=True,
    )
    deadline = time.monotonic() + 60
    import httpx

    while time.monotonic() < deadline:
        startup_log = log_path.read_text(encoding="utf-8")
        if any(token in startup_log for token in ("Traceback", "ERROR:", "Exception")):
            process.terminate()
            raise RuntimeError(
                "isolated API startup failed: " + startup_diagnostic(startup_log)
            )
        with suppress(Exception):
            if (
                httpx.get(
                    "http://127.0.0.1:" + port_value + "/api/heartbeat", timeout=2
                ).is_success
                and json.loads(factory_marker.read_text(encoding="utf-8"))["installed"]
            ):
                return process
        time.sleep(1)
    process.terminate()
    raise RuntimeError(
        "isolated API did not become ready or trace factory was not installed"
    )


def download_extract(
    client, url: str, root: Path, inventory: list[dict[str, int | str]]
) -> dict[str, object]:
    client_root = root / "client"
    archive = client_root / "attachment.zip"
    extracted = client_root / "extracted"
    client_root.mkdir()
    before = shutil.disk_usage(root).used
    started = time.monotonic()
    first = None
    with client.stream("GET", url) as response:
        if not response.is_success:
            raise RuntimeError("attachment-status-" + str(response.status_code))
        with archive.open("wb") as output:
            for chunk in response.iter_bytes(CHUNK):
                if first is None:
                    first = time.monotonic()
                output.write(chunk)
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(extracted)
    actual = digest_tree(extracted)
    expected = [
        {**row, "relative_path": "SyntheticPS3/" + str(row["relative_path"])}
        for row in inventory
    ]
    if actual != expected:
        raise RuntimeError("extracted-inventory-mismatch")
    large_source = next(row for row in inventory if row["size_bytes"] == LARGE_SIZE)
    large_extracted = next(row for row in actual if row["size_bytes"] == LARGE_SIZE)
    metrics: dict[str, object] = {
        "ttfb_ms": round(((first or time.monotonic()) - started) * 1000, 2),
        "client_attachment_bytes": archive.stat().st_size,
        "temporary_disk_growth": shutil.disk_usage(root).used - before,
        "extraction_hash_match": True,
        "source_large_sha256": large_source["sha256"],
        "extracted_large_sha256": large_extracted["sha256"],
    }
    shutil.rmtree(client_root)
    metrics["client_attachment_removed"] = not client_root.exists()
    return metrics


def expire_manifest(env: dict[str, str], manifest_id: str) -> None:
    """Advance only the disposable manifest clock, leaving lifecycle state to the API."""
    command(
        [
            "uv",
            "run",
            "python",
            "-c",
            f"""import handler.metadata
from datetime import datetime, timedelta, timezone
from handler.database.base_handler import sync_session
from models.download_manifest import DownloadManifest
with sync_session.begin() as session:
    manifest = session.get(DownloadManifest, {manifest_id!r})
    assert manifest is not None
    manifest.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
""",
        ],
        cwd=REPO / "backend",
        env=env,
    )


def archive_interval(env: dict[str, str], attachment_url: str) -> tuple[int, int]:
    """Read only persisted offsets needed to validate the redacted source trace."""
    manifest_id = attachment_url.split("/")[3]
    program = f"""import handler.metadata
import json
from handler.database.base_handler import sync_session
from models.download_manifest import DownloadManifest
start, end = 4296015872, 4296016127
with sync_session() as session:
    manifest = session.get(DownloadManifest, {manifest_id!r})
    entry = next(item for item in manifest.archive_entries if item.data_offset <= start <= item.data_offset + item.data_length - 1)
    print(json.dumps({{'start': start - entry.data_offset, 'length': min(end - start + 1, entry.data_length - (start - entry.data_offset))}}))
"""
    result = json.loads(
        command(["uv", "run", "python", "-c", program], cwd=REPO / "backend", env=env)
    )
    return int(result["start"]), int(result["length"])


def protocol(
    root: Path,
    inventory: list[dict[str, int | str]],
    password: str,
    rom_id: str,
    env: dict[str, str],
    source: Path,
    fixture_storage: Path,
    api_pid: int,
    trace_marker: Path,
    trace_path: Path,
    cache_roots: dict[str, Path],
    if_range_diagnostic_only: bool = False,
) -> dict[str, object]:
    import httpx

    base = "http://127.0.0.1:48156"
    with httpx.Client(base_url=base, timeout=120) as client:
        token_response = client.post(
            "/api/token",
            data={
                "grant_type": "password",
                "username": "phase56",
                "password": password,
                "scope": "roms.read",
            },
        )
        if not token_response.is_success:
            raise RuntimeError("protocol-auth")
        token = token_response.json()["access_token"]
        client.headers["Authorization"] = "Bearer " + token
        manifest = client.post(
            "/api/roms/" + rom_id + "/download-manifests", json={"whole_folder": True}
        )
        if not manifest.is_success:
            detail = manifest.json().get("detail", {})
            code = detail.get("code") if isinstance(detail, dict) else None
            if code in {
                "manifest_folder_inventory_unavailable",
                "manifest_source_changed",
                "manifest_unavailable",
            }:
                raise RuntimeError("protocol-manifest-" + str(code))
            raise RuntimeError("protocol-manifest-" + str(manifest.status_code))
        opaque = manifest.json()["id"]
        url = "/api/download-manifests/" + opaque + "/attachment"
        if if_range_diagnostic_only:
            return cast(dict[str, object], _if_range_diagnostic(client, url))
        matrix = {}
        cache_before = cache_inventory(cache_roots)
        with client.stream("GET", url, headers={"Range": "bytes=0-31"}) as first:
            # The isolated mapped filesystem cannot reopen a storage-issued
            # immutable generation.  Range admission is therefore deliberately
            # unavailable instead of assigning the prior ETag to mutable bytes.
            if first.status_code == 416:
                cache_after = cache_inventory(cache_roots)
                assert_no_retained_archive(cache_after)
                return {
                    "manifest_created_via_authorized_route": True,
                    "immutable_generation": "unavailable_fail_closed",
                    "range_admission": {
                        "status": first.status_code,
                        "accept_ranges": first.headers.get("accept-ranges", "absent"),
                    },
                    "application_cache": {
                        "inspected_before": cache_before,
                        "inspected_after": cache_after,
                        "no_retained_archive_artifact": True,
                    },
                    "proxy_cache": "unmeasured_no_proxy_started",
                }
            if not first.is_success:
                raise RuntimeError("protocol-initial-range")
            etag = first.headers["etag"]
            next(first.iter_bytes())
        try:
            extraction = download_extract(client, url, root, inventory)
        except Exception as error:
            detail = str(error)
            if detail.startswith(
                ("attachment-status-", "extracted-inventory-mismatch")
            ):
                raise RuntimeError("protocol-extraction-" + detail) from error
            raise RuntimeError(
                "protocol-extraction-"
                + type(error).__name__.lower()
                + "-"
                + receipt_detail(error, root)
            ) from error
        for name, headers, expected in (
            ("full", {}, 200),
            ("range", {"Range": "bytes=4294967296-4294967551"}, 206),
            ("if-range-match", {"Range": "bytes=0-31", "If-Range": etag}, 206),
            ("if-range-mismatch", {"Range": "bytes=0-31", "If-Range": '"other"'}, 200),
            ("if-match-mismatch", {"If-Match": '"other"'}, 412),
            ("invalid-range", {"Range": "bytes=0-1,3-4"}, 416),
            ("unsatisfiable", {"Range": "bytes=999999999999-"}, 416),
        ):
            started = time.monotonic()
            with client.stream("GET", url, headers=headers) as response:
                matrix[name] = {
                    "status": response.status_code,
                    "expected": expected,
                    "ttfb_ms": round((time.monotonic() - started) * 1000, 2),
                }
                if response.status_code != expected:
                    raise RuntimeError("protocol-range-" + name)
                if response.is_success:
                    next(response.iter_bytes())
        disk_before = shutil.disk_usage(root).used
        cache_before = cache_inventory(cache_roots)

        def mutate_source() -> None:
            fixture_storage.chmod(0o700)
            try:
                with (source / "PS3_DISC.SFB").open("ab") as output:
                    output.write(b"x")
            finally:
                fixture_storage.chmod(0o555)

        d11 = observe(
            client=client,
            rom_id=rom_id,
            api_pid=api_pid,
            expire_manifest=lambda manifest_id: expire_manifest(env, manifest_id),
            expected_interval=lambda attachment_url: archive_interval(
                env, attachment_url
            ),
            mutate_source=mutate_source,
            trace_marker=trace_marker,
            trace_path=trace_path,
        )
        cache_after = cache_inventory(cache_roots)
        assert_no_retained_archive(cache_after)
        return {
            "manifest_created_via_authorized_route": True,
            "matrix": matrix,
            "source_members": len(inventory),
            "client_extraction": extraction,
            "d11": {
                **d11,
                "disk": {
                    "temporary_root_growth_bytes": shutil.disk_usage(root).used
                    - disk_before,
                    "inspected_cache_before": cache_before,
                    "inspected_cache_after": cache_after,
                    "no_retained_archive_artifact": True,
                },
            },
        }


def _if_range_diagnostic(client, url: str) -> IfRangeDiagnosticReceipt:
    """Compare a matching validator without recording an opaque ETag or ZIP."""
    with client.stream("GET", url, headers={"Range": "bytes=0-31"}) as initial:
        etag = initial.headers.get("etag")
        initial_record: IfRangeInitialReceipt = {
            "status": initial.status_code,
            "accept_ranges_bytes": initial.headers.get("accept-ranges") == "bytes",
            "etag_present": etag is not None,
            "content_range_present": "content-range" in initial.headers,
            "requested_bytes_received": len(b"".join(initial.iter_bytes())) == 32,
        }
    if etag is None:
        return {
            "initial": initial_record,
            "match": {
                "sent": False,
                "status": None,
                "content_range_present": False,
                "etag_matches_initial": False,
                "requested_bytes_received": False,
            },
        }
    with client.stream(
        "GET", url, headers={"Range": "bytes=0-31", "If-Range": etag}
    ) as matching:
        match_record: IfRangeMatchReceipt = {
            "sent": True,
            "status": matching.status_code,
            "content_range_present": "content-range" in matching.headers,
            "etag_matches_initial": matching.headers.get("etag") == etag,
            "requested_bytes_received": len(b"".join(matching.iter_bytes())) == 32,
        }
    return {"initial": initial_record, "match": match_record}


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
    process = None
    fixture_storage: Path | None = None
    trace_marker: Path | None = None
    trace_path: Path | None = None
    factory_marker: Path | None = None
    cache_roots: dict[str, Path] | None = None
    cleanup_failed = False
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
        cache_roots = prepare_cache_roots(root)
        fixture_storage = source.parent.parent
        fixture_storage.chmod(0o555)
        trace_marker, trace_path, factory_marker = trace_bootstrap(root)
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
        mariadb_port = port(root, project, "mariadb", 3306, docker_env)
        postgres_port = port(root, project, "postgres", 5432, docker_env)
        redis_port = port(root, project, "redis", 6379, docker_env)
        env = app_env(root, nonce, mariadb_port, redis_port)
        wait_database_ready(env, postgres_port)
        stage = "migrations"
        receipt["migrations"] = migrations(env, postgres_port, nonce)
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
            receipt["api_start"] = "starting"
            process = start_api(root, env, trace_marker, trace_path, factory_marker)
            receipt["api_start"] = "pass"
            stage = "transfer-limit"
            receipt["transfer_limit"] = "checking"
            if (
                json.loads(factory_marker.read_text(encoding="utf-8"))["transfer_limit"]
                != 4
            ):
                raise RuntimeError("isolated transfer limit was not applied")
            receipt["transfer_limit"] = "pass"
            if args.stop_after_api_start:
                receipt["measurement"] = "stopped-after-api-start"
            elif args.stop_after_if_range_diagnostic:
                stage = "if-range-diagnostic"
                if_range_receipt = cast(
                    IfRangeDiagnosticReceipt,
                    protocol(
                        root,
                        inventory,
                        password,
                        rom_id,
                        env,
                        source,
                        fixture_storage,
                        process.pid,
                        trace_marker,
                        trace_path,
                        cache_roots,
                        if_range_diagnostic_only=True,
                    ),
                )
                receipt["if_range_diagnostic"] = if_range_receipt
                if (
                    if_range_receipt["initial"]["status"] != 206
                    or if_range_receipt["match"]["status"] != 206
                    or not if_range_receipt["match"]["etag_matches_initial"]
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
                    fixture_storage,
                    process.pid,
                    trace_marker,
                    trace_path,
                    cache_roots,
                )
        receipt["cleanup"] = "pending"
    except Exception as error:
        diagnostic = "failed"
        if stage == "migrations":
            diagnostic = (
                "postgresql" if str(error).startswith("postgresql ") else "mariadb"
            )
            message = str(error).lower()
            diagnostic += (
                "-downgrade" if " downgrade failed:" in message else "-upgrade"
            )
            for marker, category in (
                ("lost connection", "handshake"),
                ("access denied", "credentials"),
                ("unknown database", "database"),
                ("permission denied", "permissions"),
            ):
                if marker in message:
                    diagnostic += "-" + category
                    break
            else:
                diagnostic += "-migration"
        elif stage in {"protocol", "if-range-diagnostic"}:
            diagnostic = (
                type(error).__name__.lower() + "-" + receipt_detail(error, root)
            )
        elif stage == "api-start":
            message = str(error).lower()
            if "cannot import name" in message:
                diagnostic = "api-start-import"
            elif "startup failed:" in message:
                category = message.rsplit("startup failed:", 1)[1].strip()
                diagnostic = "api-start-" + category
            elif "did not become ready" in message:
                diagnostic = "api-start-timeout"
            else:
                diagnostic = "api-start-" + type(error).__name__.lower()
        elif stage == "transfer-limit":
            diagnostic = "transfer-limit-" + type(error).__name__.lower()
        elif stage == "provisioning":
            message = str(error).lower()
            if message.startswith("isolated provisioning importerror-"):
                diagnostic = message.removeprefix("isolated provisioning ")
            elif message.startswith("isolated provisioning "):
                diagnostic = message.removeprefix("isolated ")
            else:
                diagnostic = "provisioning-unknown"
            for marker, category in (
                ("read-only file system", "readonly"),
                ("permission denied", "permission"),
                ("no space left", "disk"),
                ("not a valid platform", "platform"),
                ("foreign key", "database"),
                ("import", "import"),
            ):
                if diagnostic == "provisioning-unknown" and marker in message:
                    diagnostic = "provisioning-" + category
                    break
        else:
            diagnostic = (
                type(error).__name__.lower() + "-" + receipt_detail(error, root)
            )
        receipt["failure"] = {"stage": stage, "diagnostic": diagnostic}
        publish()
    finally:
        if process is not None:
            process.send_signal(signal.SIGTERM)
            with suppress(Exception):
                process.wait(timeout=15)
        if fixture_storage is not None:
            fixture_storage.chmod(0o700)
        try:
            command(
                [
                    "docker",
                    "compose",
                    "--env-file",
                    "/dev/null",
                    "-p",
                    project,
                    "-f",
                    str(root / "compose.yaml"),
                    "down",
                    "--volumes",
                    "--remove-orphans",
                ],
                cwd=REPO,
                env=docker_env,
                timeout=180,
            )
        except Exception as error:
            cleanup_failed = True
            receipt["cleanup_error"] = type(error).__name__ + ": " + str(error)
        if not cleanup_failed and not (args.keep_on_failure and "failure" in receipt):
            shutil.rmtree(root)
            receipt["cleanup"] = "root and compose volumes removed"
        else:
            keep = Path(os.environ.get("TMPDIR", tempfile.gettempdir())) / "ki-uat-keep"
            keep.mkdir(exist_ok=True)
            reason = receipt.get("cleanup_error", receipt.get("error", "preserved"))
            (keep / ("phase-56-" + nonce + ".txt")).write_text(
                str(root) + "\n" + str(reason) + "\n"
            )
    publish()
    return 1 if "failure" in receipt or cleanup_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
