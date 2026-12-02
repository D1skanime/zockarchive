---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
plan: "02"
subsystem: download-delivery
tags: [zip64, range, manifest, source-lease]
requires:
  - phase: 56-01
    provides: Persisted-capture feasibility contract for immutable ZIP evidence
provides:
  - Versioned deterministic ZIP_STORED/ZIP64 byte layout
  - Prefix-free archive interval compositor
  - Mapping-bound archive source lease with post-stream identity verification
affects: [56-03, 56-04, 56-05, manifest-attachment-delivery]
tech-stack:
  added: []
  patterns: [deterministic ZIP64 intervals, per-interval source identity lease]
key-files:
  created:
    - backend/utils/deterministic_zip64.py
  modified:
    - backend/handler/filesystem/download_manifest_transfer.py
key-decisions:
  - "Always encode ZIP64 sentinel fields and extras under the single v1 representation."
  - "Open a source descriptor only for the entry interval selected by the layout."
patterns-established:
  - "Archive delivery composes fixed record slices and exact source intersections without prefix replay."
  - "Archive source leases compare descriptor identity before and after an interval."
requirements-completed: [D-04, D-05, D-08]
metrics:
  duration: 6min
  completed: 2026-12-02
---

# Phase 56 Plan 02: Deterministic ZIP64 Layout Summary

**A versioned stored ZIP64 layout now composes exact archive byte intervals from immutable entry facts and mapping-bound source slices without archive storage or prefix replay.**

## Performance

- **Duration:** 6 min
- **Started:** 2026-12-02T11:12:51Z
- **Completed:** 2026-12-02T11:15:03Z
- **Tasks:** 2/2
- **Files modified:** 2

## Accomplishments

- Added a compact deterministic `ZIP_STORED` ZIP64 encoder with fixed metadata,
  no data descriptors, canonical ordinals, empty comments, and exact offsets.
- Added an inclusive interval iterator that only requests source bytes which
  overlap the requested archive range.
- Added an archive-specific mapping-bound descriptor lease that validates
  persisted, open, and post-stream identity while closing its descriptor and
  concurrency slot in every completion path.

## Task Commits

1. **Task 1: Encode the versioned deterministic stored ZIP64 layout** - `a18f31a72` (feat)
2. **Task 2: Provide bounded multi-source lease reads for interval composition** - `5897ac658`, `3cd69f52c` (feat, fix)

## Files Created/Modified

- `backend/utils/deterministic_zip64.py` - Fixed-record ZIP64 layout calculation and bounded archive interval composition.
- `backend/handler/filesystem/download_manifest_transfer.py` - Archive-specific verified source lease and descriptor identity checks.

## Decisions Made

- The sole supported revision always writes the ZIP64 sentinel fields and their
  corresponding required extra records, which keeps the byte layout stable
  across small and large entries.
- The layout has no storage, path resolution, or capability access. Later
  integration must pass an already authorized mapping-bound interval callback.
- No architecture document changed because this plan introduces an unconnected
  utility and preserves the documented transfer-leaf responsibility. Plan 56-04
  will document the public attachment behavior when it becomes active.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Redirected Python bytecode cache for scoped compilation**
- **Found during:** Task 1 (Encode the versioned deterministic stored ZIP64 layout)
- **Issue:** The existing `backend/utils/__pycache__` is owned by `nobody`, so the prescribed `compileall` command could not write its `.pyc` output.
- **Fix:** Re-ran the same scoped compilation with `PYTHONPYCACHEPREFIX` set to an isolated temporary cache outside the repository.
- **Files modified:** None
- **Verification:** Both planned modules compiled successfully and scoped Trunk checks passed.
- **Committed in:** N/A (environment-only verification adjustment)

**2. [Rule 2 - Missing Critical] Connected archive lease failures to lifecycle invalidation**
- **Found during:** Task 2 verification review
- **Issue:** The first archive lease exposed an identity failure but did not require its caller to invalidate the manifest representation at the lifecycle boundary.
- **Fix:** Required an invalidation callback and invoked it for descriptor-open, read, and post-stream identity failures before terminating the interval.
- **Files modified:** `backend/handler/filesystem/download_manifest_transfer.py`
- **Verification:** Scoped compilation and Trunk validation passed after the correction.
- **Committed in:** `3cd69f52c` (follow-up to Task 2)

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 missing critical)
**Impact on plan:** The lease now has the required lifecycle handoff. No scope expanded beyond the planned task files.

## Issues Encountered

None.

## Known Stubs

None. The created and modified runtime files contain no placeholder paths or empty data sources.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 56-03 can persist the immutable revision, CRC32, canonical ordinal, and
layout evidence consumed by this primitive. Plan 56-04 can wire the existing
protected attachment route to the interval callback without changing the
forward-only Phase 55 writer or creating a second downloader.

## Self-Check: PASSED

- `backend/utils/deterministic_zip64.py` exists.
- Task commits `a18f31a72`, `5897ac658`, and `3cd69f52c` exist in Git history.
- Scoped `compileall` (with an external bytecode cache) and `trunk check` passed for both files.

---

*Phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache*
*Completed: 2026-12-02*
