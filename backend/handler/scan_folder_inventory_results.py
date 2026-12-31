"""Read bounded advisory candidate pages from locally validated inventory.

These pages do not authorize scan writes or missing-item reconciliation.
Sources may change after validation, so publication requires a fresh fence.
"""

import json
from dataclasses import dataclass
from pathlib import PurePosixPath

from sqlalchemy import select

from decorators.database import begin_session
from handler.scan_folder_cartridges import INDEPENDENT_CARTRIDGES, SINGLE_ROOT_SOURCES
from handler.scan_folder_decisions import get_folder_decision
from handler.scan_folder_directory_choices import get_directory_choice_hint
from handler.scan_folder_inventory import CLASSIFIER_VERSION
from handler.scan_folder_inventory_store import decision_watermark, lock_run
from handler.scan_inventory_contracts import InventoryEvidence
from handler.storage.read_context import MappingReadContext
from models.scan_folder_inventory import FolderInventoryObservation, FolderInventoryWork


@dataclass(frozen=True, slots=True)
class FolderCandidate:
    relative_path: str
    kind: str
    unchanged: bool
    grouped_source_files: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class FolderCandidatePage:
    mapping_id: int
    scope: str
    candidates: tuple[FolderCandidate, ...]
    continuation: tuple[int, int] | None
    complete: bool
    pending_reason: str


@begin_session
def get_folder_candidate_page(
    mapping_id,
    revision,
    actor_id,
    run_id,
    generation,
    *,
    work_cursor=0,
    observation_cursor=0,
    session=None,
):
    """Return at most 256 advisory paths, bounded by 1000 visited work rows."""
    if any(type(v) is not int or v < 0 for v in (work_cursor, observation_cursor)):
        raise ValueError("invalid_inventory_cursor")
    context = MappingReadContext(mapping_id, revision, session=session)
    mapping = context.validate()
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    if decision_watermark(session, mapping_id) != run.decision_watermark:
        run.status = "refresh_required"
        run.complete = False
    if run.status != "complete" or not run.complete:
        review = session.scalar(
            select(FolderInventoryWork.reason)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status == "pending_review",
            )
            .order_by(FolderInventoryWork.id)
            .limit(1)
        )
        context.boundary()
        return FolderCandidatePage(
            mapping_id, run.scope, (), None, False, review or run.status
        )
    baseline = None
    if run.baseline_run_id is not None:
        baseline = lock_run(
            session,
            run.baseline_run_id,
            run.baseline_generation,
            actor_id,
            mapping,
            CLASSIFIER_VERSION,
        )
        if (
            baseline.status != "complete"
            or not baseline.complete
            or baseline.scope != run.scope
        ):
            raise ValueError("inventory_baseline_unavailable")
    extensions = INDEPENDENT_CARTRIDGES.get(mapping.platform.slug, frozenset())
    deferred = (
        session.scalar(
            select(FolderInventoryWork.id)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.status == "deferred",
            )
            .limit(1)
        )
        is not None
    )
    ready_reason = (
        "deferred_subtrees_excluded"
        if deferred
        else "publication_revalidation_required"
    )
    candidates: list[FolderCandidate] = []
    cursor = (work_cursor, observation_cursor)
    for _ in range(1000):
        work = session.scalar(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                FolderInventoryWork.id >= cursor[0],
                FolderInventoryWork.status == "validated",
            )
            .order_by(FolderInventoryWork.id)
            .limit(1)
        )
        if work is None:
            context.boundary()
            return FolderCandidatePage(
                mapping_id,
                run.scope,
                tuple(candidates),
                None,
                True,
                ready_reason,
            )
        _check_local_choice(session, run, work)
        offset = cursor[1] if work.id == cursor[0] else 0
        if work.classification == "single_game":
            if offset:
                raise ValueError("invalid_inventory_cursor")
            candidates.append(
                FolderCandidate(
                    work.relative_path,
                    "nested",
                    _unchanged_work(session, baseline, work),
                )
            )
            cursor = (work.id + 1, 0)
        elif (
            work.classification == "collection"
            and work.reason == "verified_descriptor_collections"
        ):
            groups = json.loads(work.decision_context)["descriptor_groups"]
            if offset > len(groups):
                raise ValueError("invalid_inventory_cursor")
            for index, group in enumerate(groups[offset:], start=offset + 1):
                candidates.append(
                    FolderCandidate(
                        group["root"],
                        "grouped",
                        _unchanged_work(session, baseline, work),
                        tuple(PurePosixPath(p).name for p in group["members"]),
                    )
                )
                cursor = (work.id, index)
                if len(candidates) == 256:
                    break
            if cursor[1] == len(groups):
                cursor = (work.id + 1, 0)
        elif work.classification == "collection":
            rows = list(
                session.scalars(
                    select(FolderInventoryObservation)
                    .where(
                        FolderInventoryObservation.work_id == work.id,
                        FolderInventoryObservation.id > offset,
                        FolderInventoryObservation.kind == "file",
                    )
                    .order_by(FolderInventoryObservation.id)
                    .limit(256 - len(candidates))
                )
            )
            for row in rows:
                suffix = (
                    PurePosixPath(row.relative_path).suffix.lower().removeprefix(".")
                )
                allowed = extensions | (
                    SINGLE_ROOT_SOURCES.get(mapping.platform.slug, frozenset())
                    if work.reason == "single_root_source"
                    else frozenset()
                )
                if suffix not in allowed:
                    if work.reason == "local_confirmed_collection":
                        cursor = (work.id, row.id)
                        continue
                    raise ValueError("inventory_candidate_inconsistent")
                candidates.append(
                    FolderCandidate(
                        row.relative_path,
                        "flat",
                        _unchanged_file(session, baseline, work, row),
                    )
                )
                cursor = (work.id, row.id)
            if not rows:
                cursor = (work.id + 1, 0)
        elif work.classification == "evidence_only":
            cursor = (work.id + 1, 0)
        else:
            raise ValueError("inventory_classification_incomplete")
        if len(candidates) == 256:
            break
    context.boundary()
    return FolderCandidatePage(
        mapping_id,
        run.scope,
        tuple(candidates),
        cursor,
        True,
        ready_reason,
    )


def _baseline_work(session, baseline, work):
    if baseline is None:
        return None
    previous = session.scalar(
        select(FolderInventoryWork).where(
            FolderInventoryWork.run_id == baseline.id,
            FolderInventoryWork.path_digest == work.path_digest,
            FolderInventoryWork.status == "validated",
        )
    )
    if previous is None or previous.relative_path != work.relative_path:
        return None
    return previous


def _unchanged_work(session, baseline, work):
    previous = _baseline_work(session, baseline, work)
    return bool(
        previous is not None
        and previous.classification == work.classification
        and previous.subtree_digest
        and previous.subtree_digest == work.subtree_digest
        and previous.subtree_entries == work.subtree_entries
    )


def _unchanged_file(session, baseline, work, row):
    previous_work = _baseline_work(session, baseline, work)
    if previous_work is None or previous_work.classification != "collection":
        return False
    previous = session.scalar(
        select(FolderInventoryObservation).where(
            FolderInventoryObservation.work_id == previous_work.id,
            FolderInventoryObservation.path_digest == row.path_digest,
        )
    )
    return bool(
        previous is not None
        and previous.relative_path == row.relative_path
        and previous.kind == row.kind
        and previous.evidence == row.evidence
    )


def _check_local_choice(session, run, work):
    """Reject candidate pages when their own local decision has been revoked."""
    if not work.decision_context or work.reason not in {
        "local_confirmed_single_game",
        "local_confirmed_collection",
    }:
        return
    state = json.loads(work.decision_context)
    expected = "collection" if work.classification == "collection" else "single_game"
    evidence = InventoryEvidence(
        digest=state.get("listing_digest") or work.subtree_digest,
        entry_count=state["count"],
        complete=True,
        classifier_version=run.classifier_version,
    )
    if state["directories"]:
        hint = get_directory_choice_hint(
            run.mapping_id,
            run.mapping_revision,
            work.relative_path,
            evidence,
            session=session,
        )
        valid = bool(
            hint
            and not hint.pending_tree
            and hint.choice == expected
            and hint.tree_digest == work.subtree_digest
            and hint.tree_entries == work.subtree_entries
        )
    else:
        valid = (
            get_folder_decision(
                run.mapping_id,
                run.mapping_revision,
                work.relative_path,
                evidence,
                session=session,
            )
            == expected
        )
    if not valid:
        raise ValueError("inventory_choice_changed")
