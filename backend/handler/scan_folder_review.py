"""Mapping-bound structural review, distinct from game identity decisions."""

import hashlib
import json
from pathlib import PurePosixPath
from types import SimpleNamespace

from sqlalchemy import delete, func, or_, select

from decorators.database import begin_session
from handler.scan_folder_candidate_selection import candidate_matches_selection
from handler.scan_folder_collection_policy import collection_conflicts
from handler.scan_folder_decisions import _find, _mapping, save_folder_decision
from handler.scan_folder_directory_choices import save_directory_choice
from handler.scan_folder_inventory import CLASSIFIER_VERSION
from handler.scan_folder_inventory_deferred import (
    resume_partial_collection,
    start_deferral,
)
from handler.scan_folder_inventory_results import get_folder_candidate_page
from handler.scan_folder_inventory_revalidate import revalidate_page
from handler.scan_folder_inventory_store import decision_watermark, lock_run
from handler.scan_folder_review_cases import reviewable_folder_work
from handler.scan_inventory_contracts import InventoryEvidence
from handler.storage.read_context import MappingReadContext
from models.base import utc_now
from models.scan_folder_inventory import FolderInventoryRun, FolderInventoryWork
from models.scan_folder_review_request import ScanFolderReviewRequest
from models.user import User

PAGE_SIZE = 50
MAX_REVALIDATION_PAGES = 16
MAX_ACTOR_REQUESTS = 1000
REVIEW_CLEANUP_PAGE = 100


def _state(work):
    if not work.decision_context:
        return None
    state = json.loads(work.decision_context)
    if (
        not isinstance(state, dict)
        or not state.get("listing_digest")
        and not work.subtree_digest
    ):
        return None
    return state


def _evidence(run, work, state):
    return InventoryEvidence(
        digest=state.get("listing_digest") or work.subtree_digest,
        entry_count=state["count"],
        complete=True,
        classifier_version=run.classifier_version,
    )


def _case(session, mapping, run, work):
    state = _state(work)
    if not state:
        return None
    # Classified directory choices still need subtree validation before mutation.
    if work.status == "classified" and state["directories"]:
        return None
    evidence = _evidence(run, work, state)
    decision = _find(session, mapping, work.relative_path)
    prefix = work.relative_path.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    children = (
        list(
            session.scalars(
                select(FolderInventoryWork.id)
                .where(
                    FolderInventoryWork.run_id == run.id,
                    FolderInventoryWork.status == "pending_review",
                    FolderInventoryWork.relative_path.like(prefix + "/%", escape="!"),
                )
                .order_by(FolderInventoryWork.id)
                .limit(PAGE_SIZE + 1)
            )
        )
        if prefix
        else []
    )
    return {
        "work_id": work.id,
        "relative_path": work.relative_path,
        "reason": work.reason or "structure_requires_review",
        "fingerprint": evidence.digest,
        "entries": work.subtree_entries or state["count"],
        "has_directories": bool(state["directories"]),
        "defer_allowed": work.status == "pending_review",
        "decision_id": (
            decision.id if decision and decision.decision != "revoked" else None
        ),
        "decision": (
            decision.decision if decision and decision.decision != "revoked" else None
        ),
        "affected_cases": children[:PAGE_SIZE],
        "affected_cases_truncated": len(children) > PAGE_SIZE,
    }


@begin_session
def get_review_inventory(
    mapping_id,
    revision,
    actor_id,
    run_id,
    generation,
    scope,
    selected_file,
    case_cursor=0,
    candidate_cursor=(0, 0),
    *,
    session=None,
):
    context = MappingReadContext(mapping_id, revision, session=session)
    mapping = context.validate()
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    if (
        run.scope != scope
        or decision_watermark(session, mapping_id) != run.decision_watermark
    ):
        raise ValueError("inventory_refresh_required")
    rows = list(
        session.scalars(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.id > case_cursor,
                reviewable_folder_work(),
            )
            .order_by(FolderInventoryWork.id)
            .limit(PAGE_SIZE + 1)
        )
    )
    cases = [
        case for row in rows[:PAGE_SIZE] if (case := _case(session, mapping, run, row))
    ]
    page = get_folder_candidate_page(
        mapping_id,
        revision,
        actor_id,
        run_id,
        generation,
        work_cursor=candidate_cursor[0],
        observation_cursor=candidate_cursor[1],
        session=session,
    )
    validated_directories = None
    validation_directories = None
    work_phase = None
    if run.status == "pending":
        work_phase = session.scalar(
            select(FolderInventoryWork.state)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status == "pending",
                FolderInventoryWork.state.in_(
                    (
                        "listing",
                        "deferring",
                        "classify",
                        "expand",
                        "descriptor",
                        "evidence_count",
                        "fingerprint",
                        "revalidate",
                    )
                ),
            )
            .order_by(
                (FolderInventoryWork.state != "deferring"), FolderInventoryWork.id
            )
            .limit(1)
        )
    if run.status == "revalidating":
        validated_directories = session.scalar(
            select(func.count())
            .select_from(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status.in_(("validated", "deferred")),
            )
        )
        validation_directories = run.item_count
    context.boundary()
    return {
        "run_id": run.id,
        "generation": run.generation,
        "expires_at": run.expires_at,
        "mapping_id": mapping_id,
        "mapping_revision": revision,
        "scope": run.scope,
        "selected_file": selected_file,
        "status": run.status,
        "complete": run.complete,
        "entry_count": run.entry_count,
        "work_phase": work_phase,
        "validated_directories": validated_directories,
        "validation_directories": validation_directories,
        "cases": cases,
        "next_case": rows[PAGE_SIZE - 1].id if len(rows) > PAGE_SIZE else None,
        "candidates": [
            {
                "relative_path": c.relative_path,
                "kind": c.kind,
                "unchanged": c.unchanged,
                "grouped_source_files": c.grouped_source_files,
            }
            for c in page.candidates
            if candidate_matches_selection(c, selected_file)
        ],
        "candidate_continuation": page.continuation,
        "pending_reason": page.pending_reason,
    }


def _revalidate(session, context, run, work, request):
    """Advance a bounded checkpoint, retaining each listing cursor and ancestor."""
    progress = (
        json.loads(request.progress)
        if request.progress
        else {
            "path": work.relative_path,
            "cursor": 0,
            "signature": None,
        }
    )
    scratch = SimpleNamespace(id=run.id, status=run.status, complete=run.complete)
    for _ in range(MAX_REVALIDATION_PAGES):
        path = progress["path"]
        if run.scope and path != run.scope and not path.startswith(run.scope + "/"):
            raise ValueError("inventory_refresh_required")
        current = session.scalar(
            select(FolderInventoryWork).where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.relative_path == path,
            )
        )
        if current is None or not current.observed_digest:
            raise ValueError("inventory_refresh_required")
        probe = SimpleNamespace(
            id=current.id,
            run_id=run.id,
            relative_path=path,
            status="pending",
            state="revalidate",
            cursor=progress["cursor"],
            signature=progress["signature"],
        )
        before = probe.cursor
        result = revalidate_page(session, context, scratch, probe)
        if result == "validated_local":
            if path == run.scope:
                request.progress = None
                context.boundary()
                return True
            parent = str(PurePosixPath(path).parent)
            progress = {
                "path": "" if parent == "." else parent,
                "cursor": 0,
                "signature": None,
            }
        elif result == "pending" and probe.cursor > before:
            progress.update(cursor=probe.cursor, signature=probe.signature)
        else:
            raise ValueError("inventory_refresh_required")
    context.boundary()
    request.progress = json.dumps(progress, separators=(",", ":"))
    return False


def _admit_request(session, actor_id, body, digest):
    """Keep replay keys until their inventory expires, with bounded per-actor state."""
    expired = list(
        session.scalars(
            select(ScanFolderReviewRequest.id)
            .outerjoin(
                FolderInventoryRun,
                FolderInventoryRun.id == ScanFolderReviewRequest.run_id,
            )
            .where(
                ScanFolderReviewRequest.actor_id == actor_id,
                or_(
                    FolderInventoryRun.id.is_(None),
                    FolderInventoryRun.expires_at <= utc_now(),
                ),
            )
            .order_by(ScanFolderReviewRequest.id)
            .limit(REVIEW_CLEANUP_PAGE)
        )
    )
    if expired:
        session.execute(
            delete(ScanFolderReviewRequest).where(
                ScanFolderReviewRequest.id.in_(expired)
            )
        )
    count = session.scalar(
        select(func.count())
        .select_from(ScanFolderReviewRequest)
        .where(ScanFolderReviewRequest.actor_id == actor_id)
    )
    if count >= MAX_ACTOR_REQUESTS:
        raise ValueError("folder_review_request_quota")
    request = ScanFolderReviewRequest(
        actor_id=actor_id,
        request_key=body.request_key,
        payload_digest=digest,
        run_id=body.run_id,
        outcome="pending",
        decision_id=None,
    )
    session.add(request)
    session.flush()
    return request


@begin_session
def decide_folder(actor_id, body, decision_id=None, *, session=None):
    payload = body.model_dump(mode="json", exclude={"request_key"})
    action = "revoked" if decision_id is not None else payload["decision"]
    digest = hashlib.sha256(
        json.dumps(
            [payload, decision_id], sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()
    # Serialize an actor's keys across mappings as well as the mapping mutation.
    if (
        session.scalar(select(User.id).where(User.id == actor_id).with_for_update())
        is None
    ):
        raise ValueError("folder_actor_unavailable")
    mapping = _mapping(session, body.mapping_id, body.revision, lock=True)
    previous = session.scalar(
        select(ScanFolderReviewRequest).where(
            ScanFolderReviewRequest.actor_id == actor_id,
            ScanFolderReviewRequest.request_key == body.request_key,
        )
    )
    if previous:
        if previous.payload_digest != digest:
            raise ValueError("request_key_conflict")
        if previous.outcome != "pending":
            return {"decision_id": previous.decision_id, "outcome": previous.outcome}
    context = MappingReadContext(body.mapping_id, body.revision, session=session)
    run = lock_run(
        session, body.run_id, body.generation, actor_id, mapping, CLASSIFIER_VERSION
    )
    if decision_watermark(session, body.mapping_id) != run.decision_watermark:
        raise ValueError("inventory_refresh_required")
    work = session.get(FolderInventoryWork, body.work_id)
    if (
        work is None
        or work.run_id != run.id
        or (not work.relative_path and action != "later")
    ):
        raise ValueError("inventory_case_unavailable")
    state = _state(work)
    revocable_leaf = (
        action == "revoked"
        and work.status == "classified"
        and work.reason == "local_confirmed_single_game"
        and state
        and not state["directories"]
    )
    if not state or (
        work.status not in {"pending_review", "validated"} and not revocable_leaf
    ):
        raise ValueError("inventory_case_unavailable")
    evidence = _evidence(run, work, state)
    if body.fingerprint != evidence.digest:
        raise ValueError("inventory_refresh_required")
    current = _find(session, mapping, work.relative_path)
    if decision_id is not None and (current is None or current.id != decision_id):
        raise ValueError("folder_decision_unavailable")
    if action == "collection" and collection_conflicts(state):
        raise ValueError("folder_collection_conflicts_with_grouping")
    if (
        action == "single_game"
        and work.reason == "independent_or_overlapping_descriptor_groups"
    ):
        raise ValueError("folder_grouping_conflict")
    if action == "single_game":
        escaped = (
            work.relative_path.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        )
        conflict = session.scalar(
            select(FolderInventoryWork.id)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.relative_path.like(escaped + "/%", escape="!"),
                FolderInventoryWork.reason.in_(
                    (
                        "verified_descriptor_collections",
                        "independent_or_overlapping_descriptor_groups",
                    )
                ),
            )
            .limit(1)
        )
        if conflict is not None:
            raise ValueError("folder_grouping_conflict")
    request = previous or _admit_request(session, actor_id, body, digest)
    if not _revalidate(session, context, run, work, request):
        return {"decision_id": None, "outcome": "pending"}
    row = None
    if action == "later":
        start_deferral(run, work)
    else:
        if state["directories"] and action != "revoked":
            row = save_directory_choice(
                body.mapping_id,
                body.revision,
                work.relative_path,
                evidence,
                action,
                actor_id,
                reconfirm=work.reason == "confirmed_subtree_changed",
                session=session,
            )
        else:
            row = save_folder_decision(
                body.mapping_id,
                body.revision,
                work.relative_path,
                evidence,
                action,
                actor_id,
                session=session,
            )
    session.flush()
    if action == "collection" and resume_partial_collection(session, run, work, state):
        run.decision_watermark = decision_watermark(session, body.mapping_id)
        action = "collection_continued"
    request.decision_id = row.id if row else None
    request.outcome = action
    session.flush()
    return {"decision_id": request.decision_id, "outcome": request.outcome}
