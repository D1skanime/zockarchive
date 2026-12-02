---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
plan: "04"
subsystem: download-delivery
tags: [zip64, range, etag, if-range, manifest]
requires:
  - phase: 56-03
    provides: Persisted immutable ZIP64 representation and source evidence
provides:
  - Strict conditional single-range responses for persisted attachment representations
  - Mapping-bound interval leases that invalidate changed in-flight representations
affects: [56-05, 56-06, manifest-attachment-delivery]
tech-stack:
  added: []
  patterns: [representation-bound HTTP conditionals, async deterministic interval delivery]
key-files:
  created: []
  modified:
    - backend/handler/download_manifest_delivery.py
    - backend/endpoints/download_manifests.py
    - backend/utils/deterministic_zip64.py
    - backend/handler/filesystem/roms_handler.py
    - backend/handler/database/download_manifest_preflight.py
    - backend/handler/database/download_manifests_handler.py
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - "Legacy manifests without persisted representation evidence retain the Phase 55 forward-only attachment stream."
  - "A changed archive source revokes the representation and terminates the active response without replacement bytes."
patterns-established:
  - "One attachment range is planned from persisted ZIP64 facts and opens only intersecting source data through mapping-bound leases."
requirements-completed: [D-01, D-02, D-03, D-04, D-05, D-06, D-07, D-08]
metrics:
  duration: 1min
  completed: 2026-12-02
---

# Phase 56 Plan 04: Conditional ZIP64 Attachment Delivery Summary

**The protected standard attachment now serves its persisted immutable ZIP64 representation with strong ETags, exact one-range responses and no archive cache.**

## Performance

- **Duration:** 1 min
- **Started:** 2026-12-02T11:41:11Z
- **Completed:** 2026-12-02T11:42:08Z
- **Tasks:** 2/2
- **Files modified:** 7

## Accomplishments

- Added `200`, `206`, `412` and `416` handling for the persisted attachment representation, including strict Range, If-Range and If-Match validation.
- Kept the existing owner, `ROMS_READ`, visibility and lifecycle checks before conditionals reach delivery, without changing direct member or enhanced folder download paths.
- Preserved the Phase 55 forward-only attachment fallback for legacy manifests and documented the new HTTP contract.

## Task Commits

1. **Task 1: Assemble a strict conditional single-range attachment response** - `64a509792` (feat)
2. **Task 2: Forward conditionals through the existing protected endpoint without changing browser-path selection** - `329b9251f` (feat)

## Files Created/Modified

- `backend/handler/download_manifest_delivery.py` - Reconstructs validated layouts, evaluates conditional ranges and streams exact intervals.
- `backend/endpoints/download_manifests.py` - Forwards Range, If-Range and If-Match only after existing protected manifest checks.
- `backend/utils/deterministic_zip64.py` - Exposes interval segments for async lease streaming without prefix replay.
- `backend/handler/filesystem/roms_handler.py` - Adds the mapping-bound archive lease facade.
- `backend/handler/database/download_manifest_preflight.py` - Declares the archive lease capability for injected manifest filesystems.
- `backend/handler/database/download_manifests_handler.py` - Revokes a representation after a changed in-flight source.
- `docs/BACKEND_ARCHITECTURE.md` - Documents conditional attachment behavior, lifecycle failures and the legacy fallback.

## Decisions Made

- Accept only one `bytes=start-end` or `bytes=start-` range. Suffix and multipart ranges receive `416`.
- Treat weak or nonmatching If-Range as a full current `200`; treat every nonmatching If-Match as a controlled `412`.
- Do not publish a fallback response for partial persisted evidence or after an in-flight source failure, so snapshot revisions cannot be mixed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Added the archive lease integration boundary**
- **Found during:** Task 1
- **Issue:** Plans 56-02 and 56-03 supplied mapping-bound archive leases, but the filesystem facade and manifest protocol did not expose them to delivery.
- **Fix:** Added the minimal facade, protocol and invalidation callback, plus a deterministic interval-segment adapter so async HTTP streaming can await each bounded lease without buffering an archive or opening a second downloader.
- **Files modified:** `backend/utils/deterministic_zip64.py`, `backend/handler/filesystem/roms_handler.py`, `backend/handler/database/download_manifest_preflight.py`, `backend/handler/database/download_manifests_handler.py`
- **Verification:** Scoped compilation and Trunk checks passed.
- **Committed in:** `64a509792`

**2. [Rule 1 - Bug] Replaced an invalid synchronous delegation inside the async stream**
- **Found during:** Task 1 compilation
- **Issue:** The first interval generator used `yield from` inside an async generator, which Python rejects.
- **Fix:** Yield bounded lease chunks with an ordinary loop, preserving cancellation cleanup in the lease iterator.
- **Files modified:** `backend/handler/download_manifest_delivery.py`
- **Verification:** Scoped compilation and Trunk checks passed.
- **Committed in:** `64a509792`

---

**Total deviations:** 2 auto-fixed (1 Rule 2, 1 Rule 1)
**Impact on plan:** Both corrections are required for safe integration of the already-planned lease primitive. No cache, new browser downloader, tests or browser automation were added.

## Issues Encountered

None.

## Known Stubs

None. The scan found only pre-existing empty legacy ROM hash defaults outside this plan's changes; no new delivery or UI placeholder was introduced.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

The protected attachment endpoint now has the required immutable HTTP contract. Plan 56-05 can collect the explicitly deferred isolated synthetic protocol evidence; browser resume remains live-UAT-only.

## Self-Check: PASSED

- Required summary exists.
- Task commits `64a509792` and `329b9251f` exist in Git history.

*Phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache*
*Completed: 2026-12-02*
