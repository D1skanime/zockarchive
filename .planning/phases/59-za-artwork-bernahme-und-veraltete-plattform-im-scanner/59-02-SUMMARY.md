---
phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner
plan: 02
subsystem: api
tags: [fastapi, sqlalchemy, scanner, platform-storage-mapping]
requires:
  - phase: 58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene
    provides: Canonical filesystem-slug handling and corrected platform state
provides:
  - A typed scanner-only platform projection at GET /api/platforms/scannable
  - Mapping-or-current-filesystem eligibility independent of ROM count
affects: [scanner selector cache, frontend OpenAPI generation, platform storage mappings]
tech-stack:
  added: []
  patterns: [handler-owned scanner eligibility projection]
key-files:
  created: [59-02-SUMMARY.md]
  modified:
    - backend/handler/database/platforms_handler.py
    - backend/endpoints/platform.py
    - backend/endpoints/responses/platform.py
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - "Scanner eligibility is active mapping OR canonical current filesystem presence."
  - "ROM count, display name, platform slug, and missing_from_fs alone do not grant or revoke scan authority."
patterns-established:
  - "Keep the historical platform catalog separate from scanner-target projections."
requirements-completed: [SCAN-59-01, DOC-59-01]
duration: 12min
completed: 2026-12-04
---

# Phase 59 Plan 02: Scanner platform projection Summary

**Typed scanner options now derive from active storage mappings or current canonical filesystem folders, preserving valid zero-ROM platforms without a CPS3 exception.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-04T14:02:25Z
- **Completed:** 2026-12-04T14:14:25Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- Added `GET /api/platforms/scannable` with the existing platform-read permission.
- Added a handler-owned selectable projection that preserves visible mapped or physical rows and excludes stale missing/unmapped catalog rows.
- Documented the catalog-versus-scanner authority boundary in code and backend architecture documentation.

## Task Commits

Each task was committed atomically:

1. **Task 1: Implement the settled selectable-platform projection** - `4d05749cb` (feat)
2. **Task 2: Preserve the authority boundary at the implementation seam** - `359047f8b` (docs)

## Files Created/Modified

- `backend/handler/database/platforms_handler.py` - Provides the mapping-or-filesystem scanner projection.
- `backend/endpoints/platform.py` - Exposes the protected scanner-only route.
- `backend/endpoints/responses/platform.py` - Names the typed scanner response contract.
- `docs/BACKEND_ARCHITECTURE.md` - Documents the distinct catalog and scanner projections.

## Decisions Made

- Kept `GET /api/platforms` as the historical visible catalog so non-scanner consumers retain their existing contract.
- Used canonical filesystem slugs with active `PlatformStorageMapping` records as the sole scanner-authority inputs.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- `trunk fmt --check` is unsupported by the installed Trunk version. Scoped `trunk fmt --no-fix` and `trunk check` passed instead.
- Bytecode compilation could not write into existing non-writable `__pycache__` directories. A write-free AST parse confirmed the changed Python files parse successfully.

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 03 can regenerate the OpenAPI client and consume `/api/platforms/scannable` in the scanner-specific store cache.

## Self-Check: PASSED

- Confirmed task commits `4d05749cb` and `359047f8b` exist in Git history.
- Confirmed all four modified product and documentation files exist.

---
*Phase: 59-za-artwork-bernahme-und-veraltete-plattform-im-scanner*
*Completed: 2026-12-04*
