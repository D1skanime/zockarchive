"""Actor-bounded asynchronous assessment of possible local conflict links."""

import re
from datetime import datetime
from typing import Literal

from fastapi import HTTPException, Request
from pydantic import BaseModel

from decorators.auth import protected_route
from endpoints.metadata_catalog import _require_curation_enabled
from endpoints.metadata_catalog_consequences import can_inspect_local
from handler.auth.constants import Scope
from handler.metadata_catalog.editorial_consequence_analysis import (
    analysis_target,
    analyze_group,
)
from handler.redis_handler import low_prio_queue
from utils.router import APIRouter

router = APIRouter(prefix="/metadata-catalog/curation", tags=["metadata-catalog"])
_KEY = re.compile(r"^[a-f0-9]{64}$")


class ConflictAnalysisResult(BaseModel):
    state: Literal["queued", "running", "ready", "stale", "failed"]
    group_id: str | None = None
    generation_id: int | None = None
    projection_version: int | None = None
    revision: int | None = None
    identities: int | None = None
    possible_local_links: int | None = None
    recorded_catalog_evidence: int | None = None
    possible_scan_case: bool | None = None
    downstream_reach: Literal["unknown"] | None = None
    snapshot_started_at: datetime | None = None
    calculated_at: datetime | None = None


def _validate(namespace: str, group_id: str) -> None:
    if not namespace or len(namespace) > 120 or not _KEY.fullmatch(group_id):
        raise HTTPException(status_code=422, detail="invalid conflict identity")


def _job_id(request: Request) -> str:
    return f"za-conflict-analysis-{request.user.id}"


def _status(job) -> str:
    status = job.get_status()
    return getattr(status, "value", status)


@protected_route(router.post, "/conflict-analysis", [Scope.USERS_READ], status_code=202)
def prepare_conflict_analysis(
    request: Request, namespace: str, group_id: str
) -> ConflictAnalysisResult:
    _require_curation_enabled(request)
    if not can_inspect_local(request):
        raise HTTPException(status_code=403, detail="full local visibility required")
    _validate(namespace, group_id)
    try:
        expected = analysis_target(namespace, group_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail="conflict not found") from error
    try:
        job_id = _job_id(request)
        job = low_prio_queue.fetch_job(job_id)
        if job is not None and _status(job) in {
            "queued",
            "started",
            "scheduled",
            "deferred",
        }:
            if tuple(job.args[:2]) != (namespace, group_id):
                raise HTTPException(status_code=409, detail="analysis already running")
            return ConflictAnalysisResult(state="running")
        if job is not None:
            job.delete()
        low_prio_queue.enqueue_call(
            analyze_group,
            args=(namespace, group_id, expected),
            timeout=3600,
            result_ttl=3600,
            job_id=job_id,
            unique=True,
        )
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="analysis queue unavailable"
        ) from error
    return ConflictAnalysisResult(state="queued")


@protected_route(router.get, "/conflict-analysis", [Scope.USERS_READ])
def get_conflict_analysis(
    request: Request, namespace: str, group_id: str
) -> ConflictAnalysisResult:
    _require_curation_enabled(request)
    if not can_inspect_local(request):
        raise HTTPException(status_code=403, detail="full local visibility required")
    _validate(namespace, group_id)
    try:
        job = low_prio_queue.fetch_job(_job_id(request))
        if job is None or tuple(job.args[:2]) != (namespace, group_id):
            raise HTTPException(status_code=404, detail="analysis not found")
        status = _status(job)
        if status in {"queued", "deferred", "scheduled"}:
            return ConflictAnalysisResult(state="queued")
        if status == "started":
            return ConflictAnalysisResult(state="running")
        if status != "finished" or not isinstance(job.result, dict):
            return ConflictAnalysisResult(state="failed")
        result = job.result
        if result.get("state") == "ready":
            try:
                expected = analysis_target(namespace, group_id)
            except LookupError:
                return ConflictAnalysisResult(state="stale")
            if expected != (
                result["generation_id"],
                result["projection_version"],
                result["revision"],
            ):
                return ConflictAnalysisResult(state="stale")
        return ConflictAnalysisResult(**result)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="analysis queue unavailable"
        ) from error
