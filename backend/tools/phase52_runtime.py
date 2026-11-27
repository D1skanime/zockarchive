#!/usr/bin/env python3
"""Run Phase 52 acceptance evidence only in a token-scoped Phase 34 app."""

from __future__ import annotations

import argparse
import json
import os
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dialect", choices=("mariadb",), default="mariadb")
    parser.add_argument("--retain", action="store_true")
    args = parser.parse_args()
    _run(args.dialect, args.retain)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
