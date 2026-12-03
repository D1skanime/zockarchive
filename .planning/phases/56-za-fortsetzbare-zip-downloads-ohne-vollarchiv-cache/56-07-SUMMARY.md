---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
plan: "07"
subsystem: database
tags: [download-manifest, zip64, sha256, integrity, alembic]
requires:
  - phase: 56-06
    provides: persisted deterministic ZIP64 layout and manifest lifecycle
provides:
  - manifest-owned fixed-block SHA-256 evidence captured with CRC32 and member SHA-256
  - sequential archive admission that does not retain every member descriptor
affects: [56-08, archive-delivery, download-manifests]
tech-stack:
  added: []
  patterns: [same-pass block evidence, logical ZIP version, sequential descriptor preflight]
key-files:
  created: [backend/alembic/versions/0152_download_manifest_block_digests.py]
  modified: [backend/models/download_manifest.py, backend/handler/filesystem/download_manifest_transfer.py, backend/handler/database/download_manifest_preflight.py]
key-decisions:
  - "A 4 MiB SHA-256 index defines a verified logical version, never a storage snapshot."
  - "Archive preflight checks and closes each member before proceeding to the next."
patterns-established:
  - "Range capability requires complete, ordered evidence for every selected member."
requirements-completed: [D-04, D-05, D-06, D-07, D-08, D-09, D-11, D-12]
duration: 51min
completed: 2026-12-02
---

# Phase 56 Plan 07: Block-index logical-version summary

**Manifest-owned 4 MiB SHA-256 block evidence now binds a deterministic ZIP64 ETag to verified captured bytes while archive admission closes every member descriptor immediately.**

## Performance

- **Duration:** 51 min
- **Completed:** 2026-12-02T21:27:39Z
- **Tasks:** 3/3
- **Files modified:** 9

## Accomplishments

- Added portable 0152 persistence for versioned block-index metadata and ordered, cascade-owned member digests.
- Captured CRC32, whole-file SHA-256 and fixed-block SHA-256 in one authorized scan, then committed complete index facts into the archive ETag.
- Replaced range-archive admission's all-members-open behavior with sequential structural authorization and immediate descriptor closure.
- Documented preparation latency, lifecycle, index sizing and the non-snapshot integrity boundary.

## Task Commits

1. **Task 1: Persist complete versioned block evidence** - `cd0d68b8a` (feat)
2. **Task 2: Make archive preflight range-specific, sequential and descriptor-safe** - `012a12e9b` (fix)
3. **Task 3: Document logical-version boundary, index lifecycle and preparation cost** - `71e027c68` (docs)

## Files Created/Modified

- `backend/alembic/versions/0152_download_manifest_block_digests.py` - portable manifest block-digest migration.
- `backend/models/download_manifest.py` - manifest revision metadata and cascade-owned digest model.
- `backend/handler/filesystem/download_manifest_transfer.py` - one-pass 4 MiB digest capture.
- `backend/handler/database/download_manifests_handler.py` - complete-index validation, persistence and ETag binding.
- `backend/handler/database/download_manifest_preflight.py` - sequential archive admission.
- `backend/handler/download_manifest_delivery.py` - incomplete evidence remains forward-only.
- `docs/BACKEND_ARCHITECTURE.md` - operational integrity and lifecycle contract.

## Decisions Made

- 4 MiB bounds one verified source buffer while avoiding a tiny-range NAS read per request.
- Metadata checks remain diagnostics only. The persisted block index represents observed logical bytes, not an atomic local or NAS snapshot.
- Old or incomplete manifests retain the existing forward-only attachment behavior.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Syntax] Completed the final block-buffer append call.**
- **Found during:** Task 1 verification.
- **Issue:** The new final-block branch had an unclosed call.
- **Fix:** Closed the append expression before re-running static verification.
- **Files modified:** `backend/handler/filesystem/download_manifest_transfer.py`
- **Verification:** compileall and scoped Trunk passed.
- **Committed in:** `cd0d68b8a`

---

**Total deviations:** 1 auto-fixed (1 bug).

## Verification

- `PYTHONPYCACHEPREFIX=/tmp/za-56-07-pycache uv run python -m compileall -q ...` passed for all modified backend modules.
- Scoped `trunk check` passed for model, migration, transfer, preflight, delivery and documentation files.
- No pytest, Vitest, browser automation or full suite was run, as required before live UAT.

## Next Phase Readiness

Plan 56-08 must implement the bounded worker-to-async emission path and verify every output block from the persisted index before yielding source bytes. Fresh isolated evidence must replace historical receipts.

## Self-Check: PASSED

- All three task commits exist and the 0152 migration and summary are present.

---
*Phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache*
*Completed: 2026-12-02*
