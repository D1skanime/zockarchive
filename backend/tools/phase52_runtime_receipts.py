"""Sanitized comparison receipts for the disposable Phase 52 runtime."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def inventory(root: Path) -> dict[str, dict[str, Any]]:
    """Return relative paths, sizes and digests without exposing the root path."""
    return {
        path.relative_to(root).as_posix(): {
            "size": path.stat().st_size,
            "sha256": _digest(path),
        }
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def compare_zip(archive: Path, expected: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Compare a downloaded ZIP to selected source entries by safe relative path."""
    with zipfile.ZipFile(archive) as handle:
        actual = {
            entry.filename: {
                "size": entry.file_size,
                "sha256": hashlib.sha256(handle.read(entry)).hexdigest(),
            }
            for entry in handle.infolist()
            if not entry.is_dir()
        }
    return {
        "archive_members": len(actual),
        "expected_members": len(expected),
        "missing_paths": sorted(set(expected) - set(actual)),
        "extra_paths": sorted(set(actual) - set(expected)),
        "content_mismatches": sorted(
            key for key in set(expected) & set(actual) if expected[key] != actual[key]
        ),
    }


def write_receipt(path: Path, payload: dict[str, Any]) -> None:
    """Persist only safe aggregate evidence, never credentials or absolute roots."""
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
