"""Conservative overlap admission for mapped inventory candidates.

Historical source records must resolve to exactly one active mapping before
they can authorize a scan. Ambiguous or over-budget catalogs fail closed.
"""

from dataclasses import dataclass
from pathlib import PurePosixPath

from sqlalchemy import select

from decorators.database import begin_session
from exceptions.storage_exceptions import StorageResolutionError
from handler.filesystem.storage_resolver import normalize_relative_path
from handler.storage.read_context import MappingReadContext
from models.rom import Rom, RomFile
from models.storage import PlatformStorageMapping

MAX_ROMS = 4096
MAX_FILES = 16384
MAX_CANDIDATES = 256


def _inside(path: str, parent: str) -> bool:
    return path == parent or path.startswith(parent + "/")


def _relative(path: str, root: str) -> str | None:
    try:
        result = PurePosixPath(path).relative_to(PurePosixPath(root)).as_posix()
        return normalize_relative_path(result)
    except (StorageResolutionError, ValueError):
        return None


def _full(path: str, name: str) -> str:
    try:
        base = normalize_relative_path(path, allow_root=True)
        leaf = normalize_relative_path(name)
        if "/" in leaf:
            raise ValueError("invalid_leaf")
        return "/".join(part for part in (base, leaf) if part)
    except (StorageResolutionError, ValueError):
        raise ValueError("inventory_historical_mapping_ambiguous") from None


@dataclass(frozen=True, slots=True)
class SourceConflict:
    relative_path: str
    state: str
    rom_id: int | None = None


@begin_session
def inspect_folder_conflicts(mapping_id, revision, candidates, *, session=None):
    """Compare a candidate page against all provably mapped catalog paths.

    The caller must re-run this inside its write fence before publication and
    must not reconcile missing entries when any conflict is present.
    """
    paths = tuple(normalize_relative_path(path) for path in candidates)
    if len(paths) > MAX_CANDIDATES or len(set(paths)) != len(paths):
        raise ValueError("inventory_candidate_limit")
    context = MappingReadContext(mapping_id, revision)
    mapping = context.validate()
    roots = list(
        session.execute(
            select(PlatformStorageMapping.id, PlatformStorageMapping.relative_path)
            .where(
                PlatformStorageMapping.platform_id == mapping.platform_id,
                PlatformStorageMapping.active.is_(True),
            )
            .limit(257)
        )
    )
    if len(roots) > 256:
        raise ValueError("inventory_mapping_limit")
    rows = list(
        session.execute(
            select(Rom.id, Rom.fs_path, Rom.fs_name)
            .where(Rom.platform_id == mapping.platform_id)
            .order_by(Rom.id)
            .limit(MAX_ROMS + 1)
        )
    )
    if len(rows) > MAX_ROMS:
        raise ValueError("inventory_conflict_budget_exceeded")
    mapped = {}
    for row in rows:
        full_path = _full(row.fs_path, row.fs_name)
        bindings = [
            (identity, relative)
            for identity, root in roots
            if (relative := _relative(full_path, root)) is not None
        ]
        if len(bindings) != 1:
            raise ValueError("inventory_historical_mapping_ambiguous")
        if bindings[0][0] == mapping_id:
            mapped[row.id] = [bindings[0][1]]
    if mapped:
        files = list(
            session.execute(
                select(RomFile.rom_id, RomFile.file_path, RomFile.file_name)
                .where(RomFile.rom_id.in_(mapped))
                .order_by(RomFile.id)
                .limit(MAX_FILES + 1)
            )
        )
        if len(files) > MAX_FILES:
            raise ValueError("inventory_conflict_budget_exceeded")
        for row in files:
            full_path = _full(row.file_path, row.file_name)
            bindings = [
                (identity, relative)
                for identity, root in roots
                if (relative := _relative(full_path, root)) is not None
            ]
            if len(bindings) != 1 or bindings[0][0] != mapping_id:
                raise ValueError("inventory_historical_mapping_ambiguous")
            mapped[row.rom_id].append(bindings[0][1])
    results = []
    for candidate in paths:
        if any(
            other != candidate
            and (_inside(candidate, other) or _inside(other, candidate))
            for other in paths
        ):
            results.append(SourceConflict(candidate, "conflict"))
            continue
        overlapping = {
            rom_id
            for rom_id, known in mapped.items()
            if any(
                _inside(candidate, item) or _inside(item, candidate) for item in known
            )
        }
        if not overlapping:
            results.append(SourceConflict(candidate, "new"))
            continue
        if len(overlapping) == 1:
            rom_id = next(iter(overlapping))
            source, *members = mapped[rom_id]
            if source == candidate and all(
                _inside(member, source) for member in members
            ):
                results.append(SourceConflict(candidate, "exact", rom_id))
                continue
        results.append(SourceConflict(candidate, "conflict"))
    context.boundary()
    return tuple(results)
