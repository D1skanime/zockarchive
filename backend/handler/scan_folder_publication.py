"""Recheck bounded inventory evidence before a mapped game is published.

An inventory run is an observation, not a filesystem snapshot. The caller
must bind the capability to the operation and invoke this immediately before
each write; mutation after the final check remains a source-side race.
"""

from pathlib import PurePosixPath
from types import SimpleNamespace

from sqlalchemy import or_, select

from decorators.database import begin_session
from handler.filesystem.storage_resolver import normalize_relative_path
from handler.scan_collection_policy import digest_path
from handler.scan_folder_inventory import CLASSIFIER_VERSION
from handler.scan_folder_inventory_results import get_folder_candidate_page
from handler.scan_folder_inventory_revalidate import revalidate_page
from handler.scan_folder_inventory_store import decision_watermark, lock_run
from handler.storage.read_context import MappingReadContext
from models.scan_folder_inventory import FolderInventoryObservation, FolderInventoryWork

MAX_DIRECTORIES = 128
MAX_PAGES = 32


def _within(path: str, parent: str) -> bool:
    return not parent or path == parent or path.startswith(parent + "/")


@begin_session
def validate_folder_snapshot(
    mapping_id, revision, actor_id, run_id, generation, scope, *, session=None
):
    """Check the bound snapshot before accepting a scan operation."""
    normalized_scope = normalize_relative_path(scope, allow_root=True)
    page = get_folder_candidate_page(
        mapping_id, revision, actor_id, run_id, generation, session=session
    )
    if not page.complete or page.scope != normalized_scope:
        raise ValueError("inventory_refresh_required")
    return page


@begin_session
def admitted_folder_candidate(
    mapping_id, revision, actor_id, run_id, generation, relative_path, *, session=None
):
    """Resolve one exact candidate from the private, completed run."""
    path = normalize_relative_path(relative_path)
    cursor = (0, 0)
    while True:
        page = get_folder_candidate_page(
            mapping_id,
            revision,
            actor_id,
            run_id,
            generation,
            work_cursor=cursor[0],
            observation_cursor=cursor[1],
            session=session,
        )
        if not page.complete:
            raise ValueError("inventory_refresh_required")
        for candidate in page.candidates:
            if candidate.relative_path == path:
                return candidate
        if page.continuation is None:
            raise ValueError("inventory_candidate_unobserved")
        if page.continuation <= cursor:
            raise ValueError("invalid_inventory_cursor")
        cursor = page.continuation


@begin_session
def admitted_folder_selection(
    mapping_id, revision, actor_id, run_id, generation, relative_path, *, session=None
):
    """Resolve a selected file to its one admitted game or descriptor group."""
    path = normalize_relative_path(relative_path)
    cursor = (0, 0)
    selected = None
    while True:
        page = get_folder_candidate_page(
            mapping_id,
            revision,
            actor_id,
            run_id,
            generation,
            work_cursor=cursor[0],
            observation_cursor=cursor[1],
            session=session,
        )
        if not page.complete:
            raise ValueError("inventory_refresh_required")
        for candidate in page.candidates:
            members = (
                {
                    str(PurePosixPath(candidate.relative_path).parent / name)
                    for name in candidate.grouped_source_files
                }
                if candidate.kind == "grouped"
                else set()
            )
            if candidate.relative_path == path or path in members:
                if selected is not None:
                    raise ValueError("inventory_conflict_unresolved")
                selected = candidate
        if page.continuation is None:
            if selected is None:
                raise ValueError("inventory_candidate_unobserved")
            return selected
        if page.continuation <= cursor:
            raise ValueError("invalid_inventory_cursor")
        cursor = page.continuation


@begin_session
def revalidate_folder_publication(
    mapping_id, revision, actor_id, run_id, generation, relative_path, *, session=None
):
    """Revalidate a previously admitted candidate, or fail closed.

    The caller must first verify exact membership in a candidate page. Mere
    presence in the observations does not classify a file as a game.
    """
    path = normalize_relative_path(relative_path)
    context = MappingReadContext(mapping_id, revision)
    mapping = context.validate()
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    if (
        not run.complete
        or run.status != "complete"
        or not _within(path, run.scope)
        or decision_watermark(session, mapping_id) != run.decision_watermark
    ):
        raise ValueError("inventory_refresh_required")

    # The candidate's ancestors prove its reachability and its descendants
    # prove complete membership when the candidate is a directory game.
    ancestors = ["", *[str(p) for p in PurePosixPath(path).parents if str(p) != "."]]
    ancestors.append(path)
    escaped = path.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    rows = list(
        session.scalars(
            select(FolderInventoryWork)
            .where(
                FolderInventoryWork.run_id == run.id,
                or_(
                    FolderInventoryWork.path_digest.in_(
                        [digest_path(p) for p in ancestors]
                    ),
                    FolderInventoryWork.relative_path.like(escaped + "/%", escape="!"),
                ),
            )
            .order_by(FolderInventoryWork.id)
            .limit(MAX_DIRECTORIES + 1)
        )
    )
    if len(rows) > MAX_DIRECTORIES:
        raise ValueError("inventory_publication_budget_exceeded")
    selected = []
    for row in rows:
        if _within(path, row.relative_path) or _within(row.relative_path, path):
            selected.append(row)
    parent = str(PurePosixPath(path).parent)
    if parent == ".":
        parent = ""
    directory_game = any(
        row.relative_path == path and row.classification == "single_game"
        for row in selected
    )
    parent_work = next((row for row in selected if row.relative_path == parent), None)
    file_game = bool(
        parent_work
        and parent_work.classification == "collection"
        and session.scalar(
            select(FolderInventoryObservation.id).where(
                FolderInventoryObservation.work_id == parent_work.id,
                FolderInventoryObservation.path_digest == digest_path(path),
                FolderInventoryObservation.relative_path == path,
                FolderInventoryObservation.kind == "file",
            )
        )
    )
    if not directory_game and not file_game:
        raise ValueError("inventory_candidate_unobserved")

    budget = MAX_PAGES
    for row in selected:
        if row.status != "validated":
            raise ValueError("inventory_refresh_required")
        probe = SimpleNamespace(
            id=row.id,
            run_id=run.id,
            relative_path=row.relative_path,
            status="pending",
            state="revalidate",
            cursor=0,
            signature=None,
        )
        scratch_run = SimpleNamespace(id=run.id, status="complete", complete=True)
        while True:
            if budget <= 0:
                raise ValueError("inventory_publication_budget_exceeded")
            budget -= 1
            result = revalidate_page(session, context, scratch_run, probe)
            if result == "validated_local":
                break
            if result != "pending":
                raise ValueError("inventory_refresh_required")
    context.boundary()
    return True
