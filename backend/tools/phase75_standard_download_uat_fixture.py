#!/usr/bin/env python3
"""Prepare a retained, synthetic-only standard-download UAT stack.

The fixture is deliberately outside the repository and only below ``$TMPDIR``.
It mounts the generated source tree read-only into a uniquely named Compose
project. The browser UAT owner completes ordinary ZockArchive setup and scanning
in that isolated stack, so this tool never writes catalog rows directly.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess  # nosec B404: fixed local Docker Compose argv
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

REPO_ROOT = Path(__file__).resolve().parents[2]
COMPOSE_FILE = REPO_ROOT / "backend" / "docker-compose.pc-integration-test.yml"
JOB_ID = "261214-67de"
COMPOSE_PROJECT = "za75-download-261214-67de"
FIXTURE_DIRECTORY = f"ki-uat-downloads-{JOB_ID}"
ZERO_BLOCK = b"\0" * (1024 * 1024)
SPARSE_OFFSET_BYTES = 4 * 1024 * 1024 * 1024 + 512 * 1024
DEFAULT_TEMPORARY_ROOT = "/tmp"  # nosec B108: required job temp fallback


def _temporary_root() -> Path:
    return Path(os.environ.get("TMPDIR", DEFAULT_TEMPORARY_ROOT)).resolve()


def _require_temporary_descendant(path: Path) -> Path:
    resolved = path.resolve()
    temporary_root = _temporary_root()
    if resolved == temporary_root or not resolved.is_relative_to(temporary_root):
        raise ValueError("fixture root must be a descendant of $TMPDIR")
    return resolved


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(len(ZERO_BLOCK)):
            digest.update(block)
    return digest.hexdigest()


def _write_deterministic(path: Path, size_bytes: int, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    remaining = size_bytes
    ordinal = 0
    with path.open("wb") as target:
        while remaining:
            seed = hashlib.sha256(f"{label}:{ordinal}".encode()).digest()
            payload = (seed * ((len(ZERO_BLOCK) // len(seed)) + 1))[
                : min(len(ZERO_BLOCK), remaining)
            ]
            target.write(payload)
            remaining -= len(payload)
            ordinal += 1


def _write_sparse_offset_iso(path: Path) -> None:
    """Create a sparse fixture with a real tail beyond 4 GiB, not a throughput test."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as target:
        target.write(b"ZA synthetic sparse ISO header\n")
        target.seek(SPARSE_OFFSET_BYTES)
        target.write(hashlib.sha256(b"phase75-range-tail").digest() * 1024)


def _record(
    path: Path, root: Path, kind: str, *, include_sha256: bool = True
) -> dict[str, object]:
    row: dict[str, object] = {
        "path": path.relative_to(root).as_posix(),
        "kind": kind,
        "size_bytes": path.stat().st_size,
    }
    if include_sha256:
        row["sha256"] = _sha256(path)
    return row


def build_fixture(root: Path) -> dict[str, object]:
    """Build untouched originals beneath a temporary root for normal setup/scan."""
    root = _require_temporary_descendant(root)
    if root.exists():
        raise FileExistsError(f"refusing to replace retained fixture: {root}")

    game = root / "source" / "roms" / "win" / "ZA-Standarddownload-UAT"
    archive_root = game / "base" / "Archive-Set"
    companion_root = archive_root / "Begleitdateien"
    original_root = game / "extra" / "Originale"
    range_root = game / "extra" / "Range-Offset"

    archive_rows: list[dict[str, object]] = []
    for ordinal in (1, 2):
        archive = archive_root / f"ZA-UAT-Archiv.part{ordinal:02d}.rar"
        _write_deterministic(archive, 256 * 1024, f"archive-{ordinal}")
        archive_rows.append(_record(archive, root, "synthetic_archive_like_part"))

    readme = companion_root / "README.txt"
    readme.parent.mkdir(parents=True, exist_ok=True)
    readme.write_text("ZA synthetische Standarddownload-UAT-Datei\n", encoding="utf-8")
    nfo = companion_root / "RELEASE.NFO"
    nfo.write_text(
        "SYNTHETIC DATA ONLY\nKeine echte Archivprüfung.\n", encoding="utf-8"
    )

    original_iso = original_root / "ZA-UAT-Original.iso"
    _write_deterministic(original_iso, 16 * 1024 * 1024, "single-original-iso")
    sparse_iso = range_root / "ZA-UAT-Range-Offset.iso"
    _write_sparse_offset_iso(sparse_iso)

    rows = archive_rows + [
        _record(readme, root, "companion"),
        _record(nfo, root, "companion"),
        _record(original_iso, root, "synthetic_original_iso"),
        _record(
            sparse_iso,
            root,
            "sparse_range_offset_iso",
            include_sha256=False,
        ),
    ]
    manifest = {
        "fixture": f"za-standard-download-{JOB_ID}",
        "synthetic_only": True,
        "source_read_only_requirement": True,
        "setup": {
            "platform": "win",
            "game_directory": "roms/win/ZA-Standarddownload-UAT",
            "instruction": "Use the isolated browser setup and scan flow. No database seed is used.",
        },
        "files": rows,
        "range_offset": {
            "file": sparse_iso.relative_to(root).as_posix(),
            "first_real_tail_offset_bytes": SPARSE_OFFSET_BYTES,
            "purpose": "Header and numeric Range validation beyond 4 GiB only, not a 120 GB throughput claim.",
            "sha256_available": False,
        },
        "limits": {
            "archive_parts_are_real_archives": False,
            "browser_or_local_completion_verified": False,
        },
    }
    (root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def _environment(root: Path) -> dict[str, str]:
    environment = dict(os.environ)
    environment.update(
        {
            "COMPOSE_PROJECT_NAME": COMPOSE_PROJECT,
            "PHASE10_REPO_ROOT": str(REPO_ROOT),
            "PHASE10_FIXTURE_SOURCE": str(root / "source" / "roms"),
            "PHASE10_ARTIFACTS": str(root / "artifacts"),
            "ZA_UAT_LABEL": COMPOSE_PROJECT,
        }
    )
    return environment


def _compose(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    docker_executable = shutil.which("docker")
    if docker_executable is None:
        raise RuntimeError("docker executable is unavailable")
    return subprocess.run(  # nosec B603: fixed local Compose command
        [
            docker_executable,
            "compose",
            "-f",
            str(COMPOSE_FILE),
            *arguments,
        ],  # nosec B607: fixed local executable
        cwd=REPO_ROOT,
        env=_environment(root),
        check=True,
        capture_output=True,
        text=True,
    )


def _base_url(root: Path) -> str:
    port = _compose(root, "port", "nginx", "80").stdout.strip().splitlines()[-1]
    host, _, number = port.rpartition(":")
    return f"http://{'127.0.0.1' if host == '0.0.0.0' else host}:{number}"  # nosec B104: loopback-only handoff


def _wait_for_heartbeat(base_url: str, timeout_seconds: int = 120) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            with urlopen(
                f"{base_url}/api/heartbeat", timeout=2
            ) as response:  # nosec B310
                if response.status < 500:
                    return
        except (OSError, TimeoutError, URLError):
            time.sleep(1)
    raise RuntimeError("isolated UAT stack did not become ready")


def _record_retained_resources(root: Path) -> Path:
    temporary_root = _temporary_root()
    keep_file = temporary_root / "ki-uat-keep.txt"
    root_record = root.relative_to(temporary_root).as_posix()
    retained = []
    if keep_file.exists():
        retained = [
            line
            for line in keep_file.read_text(encoding="utf-8").splitlines()
            if line not in {f"compose {COMPOSE_PROJECT}", f"path {root_record}"}
        ]
    retained.extend((f"compose {COMPOSE_PROJECT}", f"path {root_record}"))
    keep_file.write_text("\n".join(retained) + "\n", encoding="utf-8")
    return keep_file


def start_stack(root: Path) -> dict[str, str]:
    """Start only this fixture's separately named Compose resources."""
    (root / "artifacts").mkdir(exist_ok=True)
    _compose(root, "up", "-d", "database", "queue", "app", "nginx")
    base_url = _base_url(root)
    _wait_for_heartbeat(base_url)
    _record_retained_resources(root)
    return {"base_url": base_url, "compose_project": COMPOSE_PROJECT}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=_temporary_root() / FIXTURE_DIRECTORY,
        help="empty descendant of $TMPDIR for this retained UAT fixture",
    )
    parser.add_argument("--start", action="store_true", help="start the isolated stack")
    arguments = parser.parse_args()
    root = _require_temporary_descendant(arguments.root)
    if root.exists():
        if not arguments.start or not (root / "manifest.json").is_file():
            raise FileExistsError(f"refusing to replace retained fixture: {root}")
    else:
        build_fixture(root)
    result: dict[str, object] = {
        "fixture_root": str(root),
        "manifest": str(root / "manifest.json"),
    }
    if arguments.start:
        result["stack"] = start_stack(root)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
