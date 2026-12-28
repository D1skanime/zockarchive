"""Fail-closed private lifecycle for the four Phase 89 service profiles.

It never discovers normal ZA configuration, pulls images or reuses services.
When a local prerequisite is absent it writes a small OPEN manifest and exits
before creating any resource.  Successful provisioning remains intentionally
limited to names that contain this invocation's nonce.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess  # nosec B404 - fixed local engine/git argument lists only
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from phase89_profile_setup import CONFIGURATION_ENVIRONMENT, load_fixture, refuse

MAIN_REVISION = "44262e34b8caf1276f7f41c1001469d564c5172a"
IMAGES = ("mariadb:11.3.2", "valkey/valkey:8")


def _engine() -> str:
    for candidate in ("docker", "podman"):
        if shutil.which(candidate):
            return candidate
    raise RuntimeError("local container engine command is unavailable")


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # nosec B603 - command construction is fixed by this tool
        command, capture_output=True, text=True, check=False
    )


def _safe_status(result: subprocess.CompletedProcess[str]) -> dict[str, int | str]:
    return {
        "exit_code": result.returncode,
        "status": "nonzero" if result.returncode else "ok",
    }


def _tmp_root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="za-phase89-"))
    root.chmod(0o700)
    return root


def _manifest(root: Path, body: dict[str, Any]) -> Path:
    path = root / "phase89-harness-manifest.json"
    path.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    path.chmod(0o600)
    return path


def _open(
    root: Path,
    command: list[str],
    result: subprocess.CompletedProcess[str] | None,
    owner: str,
) -> int:
    _manifest(
        root,
        {
            "status": "OPEN",
            "first_blocked_command": command,
            "command_status": (
                _safe_status(result)
                if result
                else {"exit_code": 127, "status": "unavailable"}
            ),
            "required_owner": owner,
            "resume_command": " ".join(command),
            "created_at": datetime.now(UTC).isoformat(),
        },
    )
    return 2


def _check_clean_environment() -> None:
    if any(os.environ.get(name) for name in CONFIGURATION_ENVIRONMENT):
        refuse("inherited database, cache, or app configuration is not allowed")


def preflight(args: argparse.Namespace) -> int:
    _check_clean_environment()
    fixture = load_fixture(args.fixture)
    root = _tmp_root()
    try:
        engine = _engine()
    except RuntimeError:
        return _open(root, ["docker", "version"], None, "local container runtime owner")
    version = _run([engine, "version", "--format", "{{.Server.Version}}"])
    if version.returncode:
        return _open(
            root,
            [engine, "version", "--format", "{{.Server.Version}}"],
            version,
            "local container runtime owner",
        )
    for image in IMAGES:
        inspect = _run([engine, "image", "inspect", "--format", "{{.Id}}", image])
        if inspect.returncode or not re.fullmatch(
            r"sha256:[a-f0-9]{64}", inspect.stdout.strip()
        ):
            return _open(
                root,
                [engine, "image", "inspect", "--format", "{{.Id}}", image],
                inspect,
                "local image cache owner",
            )
    if shutil.which("uv") is None:
        return _open(root, ["uv", "--version"], None, "local Python toolchain owner")
    for checkout, revision in (
        (args.main_checkout, MAIN_REVISION),
        (args.branch_checkout, None),
    ):
        probe = _run(["git", "-C", str(checkout), "rev-parse", "HEAD"])
        if probe.returncode or (revision and probe.stdout.strip() != revision):
            return _open(
                root,
                ["git", "-C", str(checkout), "rev-parse", "HEAD"],
                probe,
                "detached checkout owner",
            )
    disk = shutil.disk_usage(root)
    # The fixture declares a deliberately conservative local-data bound (GiB).
    bound = 180 * 1024**3 if "500k" in fixture["scales"] else 1
    if disk.free < int(bound * 1.2):
        return _open(root, ["df", "-Pk", str(root)], None, "local disk owner")
    print(
        json.dumps(
            {
                "status": "READY",
                "manifest": str(
                    _manifest(
                        root,
                        {
                            "status": "READY",
                            "fixture_sha256": hashlib.sha256(
                                args.fixture.read_bytes()
                            ).hexdigest(),
                            "disk_free_bytes": disk.free,
                        },
                    )
                ),
            },
            sort_keys=True,
        )
    )
    return 0


def run_matrix(args: argparse.Namespace) -> int:
    # Provisioning is intentionally unavailable until a reviewed app image and
    # migration contract are supplied.  Refusing here prevents accidental use
    # of host Python, normal services, or a substituted API target.
    root = _tmp_root()
    return _open(
        root,
        ["phase89-reviewed-isolated-app-image", "required"],
        None,
        "Phase 89 harness owner",
    )


def cleanup(args: argparse.Namespace) -> int:
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if manifest.get("status") not in {"OPEN", "READY"}:
        refuse("cleanup accepts only a validated incomplete harness manifest")
    root = args.manifest.parent.resolve()
    if not root.name.startswith("za-phase89-"):
        refuse("manifest is outside an exact Phase 89 temporary root")
    shutil.rmtree(root)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("preflight", "run"):
        item = sub.add_parser(name)
        item.add_argument("--fixture", type=Path, required=True)
        item.add_argument("--main-checkout", type=Path, required=True)
        item.add_argument("--branch-checkout", type=Path, required=True)
        if name == "run":
            item.add_argument("--main-revision", required=True)
            item.add_argument("--branch-revision", required=True)
            item.add_argument(
                "--scales", nargs=2, choices=("100k", "500k"), required=True
            )
    clean = sub.add_parser("cleanup")
    clean.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    return (
        preflight(args)
        if args.command == "preflight"
        else run_matrix(args) if args.command == "run" else cleanup(args)
    )


if __name__ == "__main__":
    raise SystemExit(main())
