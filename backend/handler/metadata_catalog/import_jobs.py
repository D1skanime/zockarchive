"""Bounded, owned-storage handoff for asynchronous catalog package imports."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from uuid import UUID, uuid4

from config import ROM_UPLOAD_TMP_BASE

_ROOT = ROM_UPLOAD_TMP_BASE / "metadata-catalog"


def create_import_job(payload: dict[str, object]) -> str:
    """Persist one API payload below the owned temporary root for an RQ worker."""
    job_id = str(uuid4())
    target = _ROOT / job_id
    target.mkdir(parents=True, exist_ok=False)
    (target / "package.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )
    return job_id


def read_import_job(job_id: str) -> dict[str, object]:
    """Read a UUID-addressed package without accepting a caller supplied path."""
    UUID(job_id)
    raw = (_ROOT / job_id / "package.json").read_text(encoding="utf-8")
    return json.loads(raw)


def remove_import_job(job_id: str) -> None:
    """Remove only the completed worker's bounded owned staging directory."""
    UUID(job_id)
    shutil.rmtree(Path(_ROOT / job_id), ignore_errors=True)
