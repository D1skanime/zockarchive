#!/usr/bin/env python3
"""Run Phase 52 acceptance evidence only in a token-scoped Phase 34 app."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

import phase34
from phase34_faults import build_browser, start_application
from phase34_fixtures import prepare as phase34_prepare
from ps3_folder_download_fixture import INVENTORY_NAME, create_fixture


def prepare(root: Path, repo: Path) -> tuple[Path, Path]:
    """Create the PS3 fixture inside the generated Phase 34 library only."""
    games, checkout = phase34_prepare(root, repo)
    target = games / "Sony PlayStation 3" / "Phase52 Synthetic Folder Game"
    target.parent.mkdir(parents=True, exist_ok=True)
    create_fixture(target)
    return games, checkout


def _product_sha() -> str:
    return phase34.subprocess.run(
        ["git", "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
        cwd=phase34.REPO,
    ).stdout.strip()


def _reserve_optional_network(run: phase34.Run) -> None:
    """Reserve a job-owned subnet when Docker's default pools are exhausted."""
    subnet = os.environ.get("PHASE52_NETWORK_SUBNET")
    if not subnet:
        return
    existing = phase34.subprocess.run(
        [
            "docker",
            "network",
            "ls",
            "--filter",
            f"name=^{run.project}_isolated$",
            "--quiet",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    if existing.stdout.strip():
        return
    phase34.subprocess.run(
        [
            "docker",
            "network",
            "create",
            "--internal",
            "--subnet",
            subnet,
            "--label",
            f"org.pgdp.phase34.run={run.token}",
            "--label",
            f"com.docker.compose.project={run.project}",
            "--label",
            "com.docker.compose.network=isolated",
            f"{run.project}_isolated",
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def _run(dialect: str, retain: bool) -> Path:
    phase34.host_preflight()
    phase34.COMPOSE = (
        phase34.REPO
        / ".planning/phases/33-fresh-install-first-run-pc-storage-mapping-before-library-sc/33-uat-compose.yml"
    )
    phase34.prepare = prepare
    run = phase34.Run(dialect)
    run.env["P33_GAMES"] = str(run.root / "Games")
    result = {"passed": False, "product_sha": _product_sha(), "runtime": "phase34"}
    try:
        # A previously built token-labelled browser image may be reused for a
        # follow-up evidence run. This avoids spending the runtime budget
        # rebuilding Playwright while still keeping the app stack isolated.
        image = os.environ.get("PHASE52_BROWSER_IMAGE") or build_browser(run)
        run.image = image
        _reserve_optional_network(run)
        run.start()
        fixture = run.root / "Games/Sony PlayStation 3/Phase52 Synthetic Folder Game"
        source = json.loads((fixture / INVENTORY_NAME).read_text(encoding="utf-8"))
        result["fixture"] = {
            "members": len(source["members"]),
            "totals": source["totals"],
            "required_paths": [
                "PS3_DISC.SFB",
                "PS3_GAME/PARAM.SFO",
                "PS3_GAME/USRDIR/EBOOT.BIN",
            ],
        }
        start_application(run)
        result["application"] = {"backend": "3344", "frontend": "3345"}
        run.exec(
            [
                "uv",
                "run",
                "python",
                "tools/phase35_incremental_client.py",
                "setup",
                "--stage",
                "phase52-account",
            ],
            timeout=120,
        )
        result["synthetic_account"] = "created"
        result["browser_image"] = "created"
        result["passed"] = True
    except BaseException as error:
        result["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        (run.evidence / "phase52-runtime.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        if not retain:
            run.close()
        print("PHASE52_EVIDENCE", run.evidence, flush=True)
    return run.evidence


def _resume_run(root: Path, dialect: str) -> phase34.Run:
    """Re-open a generated harness root without creating a second target.

    The host runner has a short command watchdog.  Keeping lifecycle actions
    independently resumable lets an evidence run finish without ever sharing
    a database, browser or compose project with another run.
    """
    match = re.fullmatch(r"(pgdp34-([a-f0-9]{32}))-[a-z0-9]+", root.name)
    if (
        not match
        or root.parent.resolve() != Path(os.getenv("TMPDIR", "/tmp")).resolve()
    ):
        raise RuntimeError("invalid Phase 52 harness root")
    run = object.__new__(phase34.Run)
    run.token = match.group(2)
    run.project = match.group(1)
    run.driver = dialect
    run.root = root
    run.evidence = root / "evidence"
    run.control = root / "control"
    run.env = phase34.expected_environment(run.token, dialect)
    run.env["PHASE34_MANIFEST"] = "/phase34/control/manifest.json"
    run.env["P33_GAMES"] = str(run.root / "Games")
    run.counter = 0
    run.records = []
    run.before = None
    run.runner = None
    run.manifest = None
    run.image = os.environ.get("PHASE52_BROWSER_IMAGE", phase34.IMAGE)
    return run


def _resume(root: Path, dialect: str, stage: str) -> Path:
    """Perform exactly one bounded lifecycle stage for a pre-created run."""
    phase34.host_preflight()
    phase34.COMPOSE = (
        phase34.REPO
        / ".planning/phases/33-fresh-install-first-run-pc-storage-mapping-before-library-sc/33-uat-compose.yml"
    )
    phase34.prepare = prepare
    run = _resume_run(root, dialect)
    if stage == "compose":
        # The source snapshot and fixture were written by the initial run
        # before the host watchdog ended it.  Do not recreate either.
        if not (run.root / "checkout").is_dir() or not (run.root / "Games").is_dir():
            raise RuntimeError("prepared isolated source is missing")
        _reserve_optional_network(run)
        run.compose("up", "-d", "--pull", "missing", timeout=19)
    elif stage == "verify":
        sql = run.compose("ps", "-q", "sql").stdout.strip()
        redis = run.compose("ps", "-q", "redis").stdout.strip()
        run.runner = run.compose("ps", "-q", "runner").stdout.strip()
        if not all((sql, redis, run.runner)):
            raise RuntimeError("isolated services are not ready")
        binary = "mariadb-admin" if dialect == "mariadb" else "mysqladmin"
        ready = [
            binary,
            "ping",
            "-h",
            "127.0.0.1",
            "-u" + run.env["DB_USER"],
            "-p" + run.token,
        ]
        run.command(["docker", "exec", sql, *ready], timeout=8)
        # This exact existing Phase 34 guard is used rather than a parallel
        # manifest/target scheme; its temporary manifest is mode 0600.
        run.start = phase34.Run.start.__get__(run, phase34.Run)
        # Resume the original verified portion only after services are ready.
        # `start` would recreate its source, so the small local finalizer
        # below retains Phase 34's target validation contract.
        network = run.inspect("network", run.project + "_isolated")
        manifest = {
            "token": run.token,
            "project": run.project,
            "environment": phase34.expected_environment(run.token, dialect),
            "network": {
                "name": network["Name"],
                "id": network["Id"],
                "internal": network["Internal"],
                "labels": network["Labels"],
            },
        }
        for service, identity in (("sql", sql), ("redis", redis)):
            item = run.inspect("container", identity)
            manifest[service] = {
                "id": item["Id"],
                "labels": item["Config"]["Labels"],
                "networks": [
                    entry["NetworkID"]
                    for entry in item["NetworkSettings"]["Networks"].values()
                ],
            }
        info = run.command(
            [
                "docker",
                "exec",
                "-e",
                "REDISCLI_AUTH=" + run.token,
                redis,
                "redis-cli",
                "INFO",
                "server",
            ]
        ).stdout
        manifest["redis_run_id"] = dict(
            line.split(":", 1) for line in info.splitlines() if ":" in line
        )["run_id"]
        path = run.control / "manifest.json"
        path.write_text(json.dumps(manifest, indent=2))
        path.chmod(0o600)
        phase34.validate_target(
            {**run.env, "PHASE34_MANIFEST": str(path)}, verify_redis=False
        )
        run.manifest = manifest
        run.exec(
            [
                "uv",
                "run",
                "python",
                "-c",
                "from tools.phase34_target_guard import validate_target; validate_target(); print('PASS isolated target')",
            ],
            timeout=12,
        )
    elif stage == "application":
        path = run.control / "manifest.json"
        run.manifest = json.loads(path.read_text(encoding="utf-8"))
        run.runner = run.compose("ps", "-q", "runner").stdout.strip()
        if not run.runner:
            raise RuntimeError("isolated runner is not ready")
        start_application(run)
    elif stage == "setup":
        path = run.control / "manifest.json"
        run.manifest = json.loads(path.read_text(encoding="utf-8"))
        run.runner = run.compose("ps", "-q", "runner").stdout.strip()
        # Phase 34 exposes every generated top-level folder.  Assign all of
        # them in one real setup request (rather than the Phase 35 fixture's
        # two-folder request), including the PS3 source used by this proof.
        script = (
            "from contextlib import closing\n"
            "from tools.phase35_incremental_client import login, request\n"
            "slugs={'PC':'win','Nintendo Switch':'switch','PlayStation 2':'ps2',"
            "'SNES Super Nintendo':'snes','GB GameBoy':'gb','GBA GameBoy Advance':'gba',"
            "'Nintendo 64':'n64','PSP':'psp','Sony PlayStation 3':'ps3'}\n"
            "with closing(login()) as client:\n"
            " folders=request(client,'GET','/api/setup/folders')['folders']\n"
            " names=[row['name'] for row in folders]\n"
            " missing=sorted(set(names)-set(slugs))\n"
            " assert not missing, 'unknown isolated folders'\n"
            " request(client,'POST','/api/setup/folders/assign',json={'assignments':[{'folder_name':name,'platform_slug':slugs[name]} for name in names]})\n"
            " print('PASS setup assignments count='+str(len(names)))\n"
        )
        run.exec(["uv", "run", "python", "-c", script], timeout=18)
    elif stage == "scan-start":
        path = run.control / "manifest.json"
        run.manifest = json.loads(path.read_text(encoding="utf-8"))
        run.runner = run.compose("ps", "-q", "runner").stdout.strip()
        script = (
            "from contextlib import closing\n"
            "from pathlib import Path\n"
            "from uuid import uuid4\n"
            "from tools.phase35_incremental_client import login, request\n"
            "with closing(login()) as client:\n"
            " platforms=request(client,'GET','/api/platforms')\n"
            " ps3=next(row for row in platforms if row['slug']=='ps3')\n"
            " row=request(client,'POST','/api/scan-operations',json={'request_key':str(uuid4()),'platforms':[ps3['id']],'apis':[],'type':'quick'})\n"
            " Path('/phase34/evidence/phase52-scan-id').write_text(row['id'])\n"
            " print('PASS PS3 scan requested')\n"
        )
        run.exec(["uv", "run", "python", "-c", script], timeout=18)
    elif stage == "scan-poll":
        path = run.control / "manifest.json"
        run.manifest = json.loads(path.read_text(encoding="utf-8"))
        run.runner = run.compose("ps", "-q", "runner").stdout.strip()
        script = (
            "from contextlib import closing\n"
            "from pathlib import Path\n"
            "from tools.phase35_incremental_client import login, request\n"
            "identity=Path('/phase34/evidence/phase52-scan-id').read_text().strip()\n"
            "with closing(login()) as client:\n"
            " row=request(client,'GET','/api/scan-operations/'+identity)\n"
            " Path('/phase34/evidence/phase52-scan-state').write_text(row['state'])\n"
            " print('SCAN_STATE '+row['state'])\n"
        )
        run.exec(["uv", "run", "python", "-c", script], timeout=18)
    elif stage == "browser-full":
        path = run.control / "manifest.json"
        run.manifest = json.loads(path.read_text(encoding="utf-8"))
        run.runner = run.compose("ps", "-q", "runner").stdout.strip()
        if not run.runner:
            raise RuntimeError("isolated runner is not ready")
        # The disposable snapshot receives the committed Firefox handoff fix.
        run.command(
            [
                "docker",
                "cp",
                str(
                    phase34.REPO
                    / "frontend/src/v2/composables/useBrowserDownloadQueue/index.ts"
                ),
                run.runner
                + ":/app/frontend/src/v2/composables/useBrowserDownloadQueue/index.ts",
            ]
        )
        script = (
            "from sqlalchemy import select\n"
            "from handler.database.base_handler import sync_session\n"
            "from models.rom import Rom\n"
            "with sync_session() as session:\n"
            " row=session.scalar(select(Rom).where(Rom.fs_name=='Phase52 Synthetic Folder Game'))\n"
            " assert row is not None, 'synthetic PS3 row missing'\n"
            " print(row.id)\n"
        )
        result = run.exec(["uv", "run", "python", "-c", script], timeout=18)
        rom_id = result.stdout.strip().splitlines()[-1]
        if not rom_id.isdecimal():
            raise RuntimeError("invalid synthetic ROM identity")
        local = phase34.REPO / "backend/tools/phase52_firefox_full_download.mjs"
        remote = "/app/frontend/phase52-firefox-full-download.mjs"
        run.command(["docker", "cp", str(local), run.runner + ":" + remote])
        run.exec(
            ["node", remote],
            frontend=True,
            timeout=930,
            extra={
                "PLAYWRIGHT_BROWSERS_PATH": "/ms-playwright",
                "PHASE52_BASE_URL": "http://127.0.0.1",
                "PHASE52_ROM_ID": rom_id,
                "PHASE52_FULL_ZIP": "/phase34/evidence/phase52-firefox-full.zip",
                "PHASE52_EXPECTED_ZIP_BYTES": "4295221176",
            },
        )
    else:
        raise RuntimeError("unsupported resume stage")
    return run.evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dialect", choices=("mariadb",), default="mariadb")
    parser.add_argument("--retain", action="store_true")
    parser.add_argument("--resume-root", type=Path)
    parser.add_argument(
        "--stage",
        choices=(
            "compose",
            "verify",
            "application",
            "setup",
            "scan-start",
            "scan-poll",
            "browser-full",
        ),
    )
    args = parser.parse_args()
    if bool(args.resume_root) != bool(args.stage):
        parser.error("--resume-root and --stage must be used together")
    if args.resume_root:
        _resume(args.resume_root, args.dialect, args.stage)
        return 0
    _run(args.dialect, args.retain)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
