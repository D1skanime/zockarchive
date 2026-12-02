---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
plan: "03"
subsystem: download-delivery
tags: [zip64, manifest, alembic, crc32, lifecycle]
requires:
  - phase: 56-02
    provides: Deterministic ZIP64 layout and mapping-bound archive source leases
provides:
  - Durable manifest-bound ZIP64 revision, strong ETag input and ordered entry evidence
  - Fail-closed CRC32 capture and preflight validation before archive source admission
affects: [56-04, manifest-attachment-delivery, pre-uat-evidence]
tech-stack:
  added: []
  patterns: [atomic manifest representation capture, persisted archive layout validation]
key-files:
  created:
    - backend/alembic/versions/0150_persist_download_manifest_zip_layout.py
  modified:
    - backend/models/download_manifest.py
    - backend/handler/database/download_manifests_handler.py
    - backend/handler/database/download_manifest_preflight.py
    - backend/handler/filesystem/download_manifest_transfer.py
    - backend/utils/deterministic_zip64.py
key-decisions:
  - "Persist ZIP64 layout facts in manifest-owned entries, not in a ZIP cache or source-path registry."
  - "Capture SHA-256 and CRC32 in the same mapping-bound source pass, then revalidate before final flush."
patterns-established:
  - "A resumable archive representation is admitted only when its persisted revision, ordered entries and current source identities are complete."
requirements-completed: [D-04, D-05, D-07, D-08]
metrics:
  duration: 10min
  completed: 2026-12-02
---

# Phase 56 Plan 03: Persisted Manifest ZIP64 Representation Summary

**Manifest creation now persists a deterministic ZIP64 revision, ordered CRC32-backed entry layout and strong ETag input without retaining archive bytes or source paths.**

## Performance

- **Duration:** 10 min
- **Started:** 2026-12-02T11:19:32Z
- **Completed:** 2026-12-02T11:29:32Z
- **Tasks:** 2/2
- **Files modified:** 6

## Accomplishments

- Added a cross-dialect Alembic migration and manifest-owned archive-entry schema with ownership, ordinal, CRC32 and layout constraints.
- Bound a single verified source pass to both SHA-256 and CRC32 capture, deterministic layout generation and a strong archive ETag input.
- Revalidated source identity immediately after capture and before the final persistence flush, and rejected incomplete persisted evidence before source descriptors are opened.

## Task Commits

1. **Task 1: Add the minimal restart-safe manifest representation schema** - `ba0eda20c` (feat)
2. **Task 2: Capture and revalidate representation evidence inside manifest lifecycle** - `1b75b31ee` (feat)

## Files Created/Modified

- `backend/models/download_manifest.py` - Manifest revision fields and restricted ordered archive-entry relation.
- `backend/alembic/versions/0150_persist_download_manifest_zip_layout.py` - Cross-dialect durable ZIP64 layout migration.
- `backend/handler/database/download_manifests_handler.py` - Atomic capture, layout persistence and repeated source revalidation.
- `backend/handler/database/download_manifest_preflight.py` - Fail-closed persisted-representation validation before descriptor admission.
- `backend/handler/filesystem/download_manifest_transfer.py` - Single-pass SHA-256 and CRC32 evidence capture.
- `backend/utils/deterministic_zip64.py` - Canonical strong ETag digest over deterministic layout facts.

## Decisions Made

- Keep the manifest as the only authorization and lifecycle aggregate. Archive-entry rows are owned by and constrained to its selected components and members.
- Leave legacy manifests without representation fields on the existing forward-only attachment fallback. A partial representation fails closed.
- Defer migration execution, browser work and all automated tests to the explicitly authorized later plan/UAT stages.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Captured CRC32 in the existing verified source pass**
- **Found during:** Task 2 (Capture and revalidate representation evidence inside manifest lifecycle)
- **Issue:** The planned persisted contract requires a CRC32 for every deterministic `ZIP_STORED` entry, but the existing immutable-member evidence only retained SHA-256.
- **Fix:** Extended the existing mapping-bound hash pass to compute SHA-256 and CRC32 together, then moved the pure layout ETag digest into the deterministic ZIP64 utility to keep the handler below the repository size limit.
- **Files modified:** `backend/handler/filesystem/download_manifest_transfer.py`, `backend/utils/deterministic_zip64.py`
- **Verification:** Scoped Python compilation, targeted Trunk checks and diff whitespace checks passed.
- **Committed in:** `1b75b31ee`

---

**Total deviations:** 1 auto-fixed (1 missing critical)
**Impact on plan:** The added capture field and pure utility are necessary for the planned persisted representation and preserve the single-source-pass, no-cache boundary.

## Issues Encountered

- Full model-mapper diagnostics require the repository's runtime auth-secret configuration even without database access. The planned static compilation and targeted lint checks do not require that configuration and passed; no runtime, service or database was started.

## Known Stubs

None. The changed production files contain no placeholder data or unwired rendering paths.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 56-04 can reconstruct the versioned layout exclusively from manifest-owned evidence, apply its conditional range matrix, and retain the existing forward-only fallback for legacy or invalid representations. Migration upgrade/downgrade evidence remains reserved for the isolated Plan 56-05 harness.

## Self-Check: PASSED

- Required summary, model, migration and lifecycle files exist.
- Task commits `ba0eda20c` and `1b75b31ee` exist in Git history.

---

*Phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache*
*Completed: 2026-12-02*
