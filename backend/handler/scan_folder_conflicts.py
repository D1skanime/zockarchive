"""Conservative overlap admission for mapped inventory candidates.

Historical source records must resolve to exactly one active mapping before
they can authorize a scan. Ambiguous catalog records fail closed.
"""

from dataclasses import dataclass
from pathlib import PurePosixPath

from sqlalchemy import select

from decorators.database import begin_session, join_shared_writer
from exceptions.storage_exceptions import StorageResolutionError
from handler.database.catalog_visibility import physical_catalog_predicate
from handler.filesystem.storage_resolver import normalize_relative_path
from handler.storage.read_context import MappingReadContext
from models.rom import Rom, RomFile
from models.storage import PlatformStorageMapping

ROM_PAGE_SIZE = 256
FILE_PAGE_SIZE = 512
MAX_CANDIDATES = 256


def _inside(path: str, parent: str) -> bool:
    return not parent or path == parent or path.startswith(parent + "/")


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
@join_shared_writer
def inspect_folder_conflicts(
    mapping_id, revision, candidates, *, groups=None, session=None
):
    """Compare a candidate page against all provably mapped catalog paths.

    The caller must re-run this inside its write fence before publication and
    must not reconcile missing entries when any conflict is present.
    """
    paths = tuple(normalize_relative_path(path) for path in candidates)
    if len(paths) > MAX_CANDIDATES or len(set(paths)) != len(paths):
        raise ValueError("inventory_candidate_limit")
    groups = groups or {}
    if set(groups) - set(paths):
        raise ValueError("inventory_candidate_limit")
    members = {
        path: frozenset(
            normalize_relative_path(item) for item in groups.get(path, (path,))
        )
        for path in paths
    }
    if any(path not in members[path] for path in paths):
        raise ValueError("inventory_candidate_limit")
    if any(
        members[a] & members[b]
        for index, a in enumerate(paths)
        for b in paths[index + 1 :]
    ):
        raise ValueError("inventory_candidate_limit")
    # A platform lock cannot refresh a repeatable-read transaction's snapshot.
    if session.info.get("folder_scan_lock_scope") is not None:
        connection = session.connection()
        if connection.get_isolation_level() != "READ COMMITTED":
            raise ValueError("inventory_conflict_isolation_unsupported")
    context = MappingReadContext(mapping_id, revision, session=session)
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
    owners: dict[str, set[int]] = {path: set() for path in paths}
    exact: dict[str, int] = {}
    invalid_exact: set[str] = set()
    ambiguous: set[str] = set()

    def record(path, rom_id, *, uncertain=False):
        for candidate in paths:
            if any(
                _inside(member, path) or _inside(path, member)
                for member in members[candidate]
            ):
                if uncertain:
                    ambiguous.add(candidate)
                # Two distinct owners suffice to establish an irreducible conflict.
                if len(owners[candidate]) < 2:
                    owners[candidate].add(rom_id)

    last_rom = 0
    while True:
        rows = list(
            session.execute(
                select(Rom.id, Rom.fs_path, Rom.fs_name)
                .where(
                    physical_catalog_predicate(),
                    Rom.platform_id == mapping.platform_id,
                    Rom.id > last_rom,
                )
                .order_by(Rom.id)
                .limit(ROM_PAGE_SIZE)
            )
        )
        if not rows:
            break
        last_rom = rows[-1].id
        mapped = {}
        unrelated = set()
        for row in rows:
            full_path = _full(row.fs_path, row.fs_name)
            bindings = [
                (identity, relative)
                for identity, root in roots
                if (relative := _relative(full_path, root)) is not None
            ]
            if len(bindings) != 1:
                # An orphan from a different, removed mapping cannot overlap
                # this mapping. An ancestor or descendant remains ambiguous:
                # it could own this candidate or an entire collection.
                relative = _relative(full_path, mapping.relative_path)
                if relative is not None:
                    record(relative, row.id, uncertain=True)
                elif _inside(mapping.relative_path, full_path):
                    for candidate in paths:
                        record(candidate, row.id, uncertain=True)
                unrelated.add(row.id)
                continue
            if bindings[0][0] == mapping_id:
                relative = bindings[0][1]
                mapped[row.id] = relative
                record(relative, row.id)
                if relative in owners:
                    exact[relative] = row.id
            else:
                unrelated.add(row.id)
        last_file = 0
        while mapped or unrelated:
            files = list(
                session.execute(
                    select(
                        RomFile.id, RomFile.rom_id, RomFile.file_path, RomFile.file_name
                    )
                    .where(
                        RomFile.rom_id.in_(set(mapped) | unrelated),
                        RomFile.id > last_file,
                    )
                    .order_by(RomFile.id)
                    .limit(FILE_PAGE_SIZE)
                )
            )
            if not files:
                break
            last_file = files[-1].id
            for row in files:
                source = mapped.get(row.rom_id)
                if (
                    row.file_path == "."
                    and source is not None
                    and row.file_name == PurePosixPath(source).name
                ):
                    # Flat files scanned through a narrowed handler use its root.
                    full_path = "/".join(
                        part for part in (mapping.relative_path, source) if part
                    )
                else:
                    full_path = _full(row.file_path, row.file_name)
                if row.rom_id in unrelated:
                    relative = _relative(full_path, mapping.relative_path)
                    if relative is not None:
                        record(relative, row.rom_id, uncertain=True)
                    elif _inside(mapping.relative_path, full_path):
                        for candidate in paths:
                            record(candidate, row.rom_id, uncertain=True)
                    continue
                bindings = [
                    (identity, relative)
                    for identity, root in roots
                    if (relative := _relative(full_path, root)) is not None
                ]
                if len(bindings) != 1 or bindings[0][0] != mapping_id:
                    # Older file records can be relative to their ROM's mapping.
                    # Consider both interpretations; a relevant ambiguity remains
                    # a conflict, while an unrelated file cannot block this page.
                    possible = {full_path}
                    relative_full = _relative(full_path, mapping.relative_path)
                    if relative_full is not None:
                        possible.add(relative_full)
                    for possible_path in possible:
                        record(possible_path, row.rom_id, uncertain=True)
                    continue
                relative = bindings[0][1]
                record(relative, row.rom_id)
                source = mapped[row.rom_id]
                if source in owners and not any(
                    _inside(relative, member) for member in members[source]
                ):
                    invalid_exact.add(source)
    results = []
    for candidate in paths:
        if any(
            other != candidate
            and (_inside(candidate, other) or _inside(other, candidate))
            for other in paths
        ):
            results.append(SourceConflict(candidate, "conflict"))
            continue
        overlapping = owners[candidate]
        if not overlapping:
            results.append(SourceConflict(candidate, "new"))
            continue
        if len(overlapping) == 1 and candidate not in ambiguous:
            rom_id = next(iter(overlapping))
            if exact.get(candidate) == rom_id and candidate not in invalid_exact:
                results.append(SourceConflict(candidate, "exact", rom_id))
                continue
        results.append(SourceConflict(candidate, "conflict"))
    context.boundary()
    return tuple(results)
