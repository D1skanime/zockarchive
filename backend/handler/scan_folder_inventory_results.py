"""Read bounded advisory candidate pages from locally validated inventory.

These pages do not authorize scan writes or missing-item reconciliation.
Sources may change after validation, so publication requires a fresh fence.
"""

from dataclasses import dataclass
from pathlib import PurePosixPath

from sqlalchemy import select

from decorators.database import begin_session
from handler.metadata.ss_main_file_candidates import FOLDER_CARTRIDGE_EXTENSIONS
from handler.scan_folder_inventory import CLASSIFIER_VERSION
from handler.scan_folder_inventory_store import lock_run
from handler.storage.read_context import MappingReadContext
from models.scan_folder_inventory import FolderInventoryObservation, FolderInventoryWork


@dataclass(frozen=True, slots=True)
class FolderCandidate:
    relative_path: str
    kind: str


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
    context = MappingReadContext(mapping_id, revision)
    mapping = context.validate()
    run = lock_run(session, run_id, generation, actor_id, mapping, CLASSIFIER_VERSION)
    if run.status != "coverage_complete" or run.complete:
        raise ValueError("inventory_coverage_required")
    extensions = FOLDER_CARTRIDGE_EXTENSIONS.get(mapping.platform.slug, frozenset())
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
                False,
                "publication_revalidation_required",
            )
        offset = cursor[1] if work.id == cursor[0] else 0
        if work.classification == "single_game":
            if offset:
                raise ValueError("invalid_inventory_cursor")
            candidates.append(FolderCandidate(work.relative_path, "nested"))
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
                if suffix not in extensions:
                    if work.reason == "local_confirmed_collection":
                        cursor = (work.id, row.id)
                        continue
                    raise ValueError("inventory_candidate_inconsistent")
                candidates.append(FolderCandidate(row.relative_path, "flat"))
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
        False,
        "publication_revalidation_required",
    )
