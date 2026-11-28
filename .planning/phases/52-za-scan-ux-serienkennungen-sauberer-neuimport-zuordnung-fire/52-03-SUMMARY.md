---
phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire
plan: 03
subsystem: database
tags: [sqlalchemy, alembic, catalog-lifecycle, scan]
requires:
  - phase: 06-safe-lifecycle-and-legacy-migration
    provides: Retained catalog identity and owned cleanup intent lifecycle
provides:
  - Transactional, exact catalog scan exclusions
  - One scanner filter shared by enumeration and count
  - Committed per-item catalog-removal outcomes
affects: [52-04, catalog-removal, scan]
tech-stack:
  added: []
  patterns:
    - Exact scan identities are stored separately from broad YAML filename filters.
    - Destructive API success reflects the lifecycle transaction, not client-side follow-up work.
key-files:
  created:
    - backend/alembic/versions/0143_exact_catalog_exclusions.py
  modified:
    - backend/models/catalog_lifecycle.py
    - backend/handler/database/catalog_lifecycle_handler.py
    - backend/handler/filesystem/roms_handler.py
    - backend/endpoints/responses/rom.py
    - backend/endpoints/roms/__init__.py
key-decisions:
  - "Persist platform, normalized logical path, and nestedness as the exact exclusion identity."
  - "Keep YAML filename filters as the first scan filter and apply durable identities after them."
patterns-established:
  - "Catalog removal computes authoritative scan identity while holding the lifecycle lock."
requirements-completed: [CATALOG-52]
duration: 18min
completed: 2026-11-27
---

# Phase 52 Plan 03: Exact Catalog Exclusion Summary

**Transactional exact catalog exclusions pair removal outcomes with one shared scanner filter while preserving retained user data and asynchronous cleanup ownership.**

## Performance

- **Duration:** 18 min
- **Started:** 2026-11-27T12:28:00Z
- **Completed:** 2026-11-27T12:46:47Z
- **Tasks:** 2/2
- **Files modified:** 6

## Accomplishments

- Added a portable, reversible migration and durable uniqueness constraint for exact platform/path/nested scan exclusions.
- Extended catalog removal with explicit per-item exclusion intent and committed per-item outcome state, without exposing a filesystem path.
- Bound persistence to the existing lifecycle transaction, then applied the same DB exclusion filter after existing YAML filters in both scan enumeration and count paths.

## Task Commits

1. **Task 1: Define durable exact exclusion and removal outcome contracts** - `dfc4cdb23` (feat)
2. **Task 2: Make removal atomic and preserve safe asynchronous cleanup** - `25f039a98` (feat)

## Files Created/Modified

- `backend/alembic/versions/0143_exact_catalog_exclusions.py` - Creates and drops the portable exact-exclusion table and index.
- `backend/models/catalog_lifecycle.py` - Defines the lifecycle-owned exclusion identity.
- `backend/handler/database/catalog_lifecycle_handler.py` - Persists a computed exclusion inside the removal transaction.
- `backend/handler/filesystem/roms_handler.py` - Uses one durable-exclusion helper for scan listing and count.
- `backend/endpoints/responses/rom.py` - Defines explicit removal intent and committed result fields.
- `backend/endpoints/roms/__init__.py` - Passes protected per-item intent to the lifecycle owner.

## Decisions Made

- Exact exclusions use the scanner's normalized logical identity and nestedness, rather than the broad filename-only YAML lists.
- The scanner retains legacy YAML semantics first, then excludes only a matching durable identity before counting or constructing an `FSRom`.
- Existing retained identity and cleanup-intent ownership remain authoritative, so catalog removal retains saves, states, and play sessions while asynchronously managed cleanup remains separate.

## Deviations from Plan

None - plan executed exactly as written.

## Verification

- `git diff --check` passed.
- Scoped `trunk check` passed for every changed source file, with the migration explicitly checked using `--force`.
- Scoped AST parsing passed for all six changed Python files.
- No tests, browser automation, deployments, NAS access, runtime stack changes, or source-ROM mutation were performed, as required by the Phase 52 validation contract.

## Issues Encountered

- A multi-file scoped Trunk invocation reported an internal Trunk error twice. Re-running the same paths individually passed, and the migration passed with `--force`; no source diagnostic was reported.

## Known Stubs

None.

## Next Phase Readiness

- Plan 52-04 can submit the generated per-item exclusion intent and consume committed outcomes after Phase 52's serialized generated-contract step.
- The Phase 52 generated OpenAPI contract remains intentionally deferred to its designated serialized owner.

## Self-Check: PASSED

- Confirmed all six implementation files exist and both task commits are present in Git history.

*Phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire*
*Completed: 2026-11-27*
