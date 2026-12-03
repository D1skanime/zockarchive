"""Application provisioning and disposable ASGI runtime for the ZIP64 harness."""

from __future__ import annotations

import json
import os
import re
import subprocess  # nosec B404, this manual tool runs fixed local commands.
import time
from contextlib import suppress
from pathlib import Path

from deterministic_zip64_harness_support import REPO, command, startup_diagnostic


def seed_script(
    source: Path, inventory: list[dict[str, int | str]], password: str
) -> str:
    payload = json.dumps(inventory)
    return f"""import json, os, secrets
from passlib.context import CryptContext
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session
import models.rom, models.assets, models.catalog_lifecycle, models.client_token
import models.collection, models.device, models.device_save_sync, models.download_archive_set
import models.download_manifest, models.download_transfer, models.firmware, models.mapping_preview
import models.music, models.owned_media_cleanup, models.pc_automation, models.pc_component_owned_media_placement
import models.permission, models.platform, models.play_session, models.rom_version_transition
import models.save_backup, models.scan_collection, models.scan_inventory, models.scan_operation
import models.setup_folder_exclusion, models.storage, models.sync_session, models.user
from models.platform import Platform
from models.rom import Rom, RomComponent, RomComponentKind, RomComponentManifestMember
from models.storage import PlatformStorageMapping, StorageRoot
from models.user import Role, User
inventory=json.loads({payload!r})
engine=create_engine(URL.create("mariadb+mariadbconnector", username=os.environ["DB_USER"], password=os.environ["DB_PASSWD"], host=os.environ["DB_HOST"], port=int(os.environ["DB_PORT"]), database=os.environ["DB_NAME"]))
with Session(engine) as session, session.begin():
 user=User(username="phase56",email="phase56@example.invalid",hashed_password=CryptContext(schemes=["bcrypt"]).hash({password!r}),role=Role.ADMIN)
 platform=Platform(name="Synthetic PS3",slug="synthetic-ps3",fs_slug="PS3")
 root=StorageRoot(name="Phase56",container_path={str(source.parent.parent)!r},mode="external_read_only")
 session.add_all([user,platform,root]); session.flush()
 session.add(PlatformStorageMapping(platform_id=platform.id,storage_root_id=root.id,relative_path="PS3",active=True))
 rom=Rom(platform_id=platform.id,fs_name="SyntheticPS3",fs_name_no_tags="SyntheticPS3",fs_name_no_ext="SyntheticPS3",fs_extension="",fs_path="PS3",fs_size_bytes=sum(row["size_bytes"] for row in inventory),incarnation_token=secrets.token_hex(16),name="Synthetic PS3")
 session.add(rom); session.flush()
 component=RomComponent(rom_id=rom.id,relative_path="folder-download",kind=RomComponentKind.FOLDER,manifest_members=[RomComponentManifestMember(relative_path=row["relative_path"],size_bytes=row["size_bytes"],sha256=row["sha256"],missing_from_fs=False) for row in inventory])
 session.add(component); session.flush(); print(rom.id)
engine.dispose()
"""


def provision_rom(
    source: Path,
    inventory: list[dict[str, int | str]],
    password: str,
    env: dict[str, str],
) -> str:
    result = subprocess.run(  # nosec B603 B607, fixed local Python argv.
        ["uv", "run", "python", "-c", seed_script(source, inventory, password)],
        cwd=REPO / "backend",
        env=env,
        capture_output=True,
        text=True,
    )  # nosec B603 B607
    if result.returncode:
        error_output = result.stderr + "\n" + result.stdout
        classes = re.findall(
            r"^(?:[A-Za-z_][A-Za-z0-9_]*\.)*([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception)):",
            error_output,
            re.MULTILINE,
        )
        error_class = classes[-1] if classes else "exit-" + str(result.returncode)
        import_name = re.search(
            r"cannot import name '([A-Za-z_][A-Za-z0-9_]*)'", error_output
        )
        suffix = "-" + import_name.group(1) if import_name else ""
        raise RuntimeError("isolated provisioning " + error_class + suffix)
    return result.stdout.strip().splitlines()[-1]


def trace_bootstrap(root: Path) -> tuple[Path, Path, Path]:
    trace_dir = root / "trace"
    trace_dir.mkdir()
    marker, trace_path, factory_marker = (
        trace_dir / "enabled",
        trace_dir / "source-reads.jsonl",
        trace_dir / "factory-installed.json",
    )
    marker.touch()
    trace_path.touch()
    (trace_dir / "trace_entry.py").write_text(
        "import json, os\nfrom pathlib import Path\n"
        "def create_app():\n import handler.metadata\n from main import app\n from handler.filesystem import download_manifest_transfer as transfer\n from handler.filesystem.roms_handler import _download_manifest_transfer_limiter\n marker=Path(os.environ['ZA_D11_TRACE_MARKER']); output=Path(os.environ['ZA_D11_TRACE_FILE']); installed=Path(os.environ['ZA_D11_FACTORY_MARKER'])\n old_read_block=transfer._read_verified_archive_block\n def traced_read_block(open_source, rom, member, block):\n  data=old_read_block(open_source, rom, member, block)\n  if marker.exists():\n   with output.open('a', encoding='utf-8') as stream: stream.write(json.dumps({'start':block.ordinal * transfer.DOWNLOAD_MANIFEST_BLOCK_SIZE_BYTES,'length':len(data)})+'\\n')\n  return data\n transfer._read_verified_archive_block=traced_read_block\n installed.write_text(json.dumps({'installed':True,'transfer_limit':_download_manifest_transfer_limiter.max_concurrency})+'\\n', encoding='utf-8')\n return app\n",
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
    port_value, log_path = "48156", root / "api-startup.log"
    log = log_path.open("w", encoding="utf-8")
    process = subprocess.Popen(  # nosec B603 B607, fixed local uvicorn argv.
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
    )  # nosec B603,B607
    import httpx

    deadline = time.monotonic() + 60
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


def expire_manifest(env: dict[str, str], manifest_id: str) -> None:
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
 manifest=session.get(DownloadManifest, {manifest_id!r}); assert manifest is not None
 manifest.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
""",
        ],
        cwd=REPO / "backend",
        env=env,
    )


def archive_interval(env: dict[str, str], attachment_url: str) -> tuple[int, int]:
    manifest_id = attachment_url.split("/")[3]
    program = f"""import handler.metadata, json
from handler.database.base_handler import sync_session
from models.download_manifest import DownloadManifest
start,end=4296015872,4296016127
with sync_session() as session:
 manifest=session.get(DownloadManifest, {manifest_id!r}); entry=next(item for item in manifest.archive_entries if item.data_offset <= start <= item.data_offset + item.data_length - 1)
 print(json.dumps({{'start':start-entry.data_offset,'length':min(end-start+1,entry.data_length-(start-entry.data_offset))}}))
"""
    result = json.loads(
        command(["uv", "run", "python", "-c", program], cwd=REPO / "backend", env=env)
    )
    return int(result["start"]), int(result["length"])
