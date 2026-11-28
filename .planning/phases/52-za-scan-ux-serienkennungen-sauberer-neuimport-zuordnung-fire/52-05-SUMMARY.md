---
phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire
plan: "05"
subsystem: api
tags: [fastapi, sqlalchemy, alembic, openapi, optimistic-concurrency]
requires:
  - phase: 52-03
    provides: Typed catalog-removal contract included in the serialized OpenAPI generation.
  - phase: 52-07
    provides: Typed manifest attachment contract included in the serialized OpenAPI generation.
provides:
  - Append-only scan-originated ROM version transition provenance.
  - Bounded 409 classification for one completed scan replacement.
  - Generated TypeScript contracts for all Phase 52 backend schema changes.
affects: [MATCH-52, manual-match, scan-operations, frontend-generated-api]
tech-stack:
  added: []
  patterns:
    - Scan write provenance is recorded transactionally at the existing ROM persistence boundary.
    - A stale optimistic version is retryable only after one exact completed scan transition proves it safe.
key-files:
  created:
    - backend/models/rom_version_transition.py
    - backend/alembic/versions/0144_rom_scan_version_transitions.py
    - frontend/src/__generated__/models/RomVersionConflictDetail.ts
  modified:
    - backend/handler/database/roms_handler.py
    - backend/endpoints/roms/__init__.py
    - backend/endpoints/responses/rom.py
    - frontend/src/__generated__/index.ts
key-decisions:
  - "Return only a typed reason and canonical version, never transition history or a blanket retry grant."
  - "Require one exact prior version, current incarnation, current canonical version, and a completed scan operation."
  - "Generate the Phase 52 frontend contract once from a disposable local FastAPI OpenAPI instance."
patterns-established:
  - "Keep model package exports lazy when a provenance model must reference a database-context helper."
requirements-completed: [MATCH-52]
duration: 19min
completed: 2026-11-27
---

# Phase 52 Plan 05: Bounded Scan Conflict Recovery Summary

**Completed scan replacements now leave append-only server evidence that permits exactly one typed canonical-version refresh, while all unproven conflicts remain ordinary 409 responses.**

## Performance

- **Duration:** 19 min
- **Started:** 2026-11-27T12:56:00Z
- **Completed:** 2026-11-27T13:15:20Z
- **Tasks:** 2/2
- **Files modified:** 21

## Accomplishments

- Added a portable, reversible transition table that records a scan operation, ROM incarnation, and before/after version inside the existing ROM write transaction.
- Restricted `scan_replaced_version` to exactly one matching transition whose operation ended `completed` or `completed-with-warnings` and whose target remains the live ROM version.
- Published `RomVersionConflictDetail` and ran Phase 52's sole generated-contract update from a disposable local FastAPI OpenAPI instance.

## Task Commits

1. **Task 1: Define the bounded stale-match conflict projection** - `dff40669b` (feat)
2. **Task 2: Produce classified-conflict evidence for final documentation** - `18660193a` (feat)
3. **Task 2 follow-up: Normalize generated API files for repository diff checks** - `af02a91ec` (fix)

## Files Created/Modified

- `backend/models/rom_version_transition.py` - Defines append-only scan replacement evidence and the constrained classifier query.
- `backend/alembic/versions/0144_rom_scan_version_transitions.py` - Creates and drops the portable provenance table and lookup index.
- `backend/handler/database/roms_handler.py` - Records scan-only transitions after persisted ROM updates or merges.
- `backend/handler/database/scan_write_fence.py` - Exposes only the active scan operation identity to the provenance owner.
- `backend/endpoints/responses/rom.py` - Defines the bounded conflict-detail wire schema.
- `backend/endpoints/roms/__init__.py` - Emits the typed 409 only for proven scan replacements.
- `frontend/src/__generated__/` - Contains the one serialized Phase 52 OpenAPI update, including catalog exclusions, manifest attachment, and scan-conflict models.

## Decisions Made

- A client receives the current canonical timestamp only after the server proves an exact, completed scan replaced its submitted version. Missing, duplicate, manual, failed, cancelled, changed-incarnation, and subsequent-update cases remain non-retryable conflicts.
- The provenance model is exported lazily from `models` so normal package initialization cannot recursively initialize database handlers.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Removed new model export import cycle**
- **Found during:** Task 2, while starting the disposable FastAPI OpenAPI instance.
- **Issue:** Eagerly exporting the provenance model imported the database scan fence while the `models` package was initializing, causing a `handler.database` and `handler.filesystem` circular import.
- **Fix:** Deferred the export and the scan-context helper import until they are requested at runtime.
- **Files modified:** `backend/models/__init__.py`, `backend/models/rom_version_transition.py`
- **Verification:** The prior baseline and corrected current checkout both imported `main:app`; the current app produced an OpenAPI schema referencing `RomVersionConflictDetail`.
- **Committed in:** `dff40669b`

**2. [Rule 1 - Bug] Normalized generated file endings**
- **Found during:** Task 2 final verification.
- **Issue:** The authoritative generator output left a trailing blank line in five new model files, causing `git diff --check` to fail.
- **Fix:** Removed only those terminal blank lines without changing generated declarations.
- **Files modified:** `frontend/src/__generated__/models/CatalogRemovalRequestItem.ts`, `DownloadManifestAttachmentSchema.ts`, `RomVersionConflictDetail.ts`, `SetupFolderAdministrationResponse.ts`, `SetupFolderAdministrationSchema.ts`
- **Verification:** `git diff --check dff40669b^..HEAD` passed after the correction.
- **Committed in:** `af02a91ec`

---

**Total deviations:** 2 auto-fixed (2 Rule 1 bugs).
**Impact on plan:** Required to generate the authoritative OpenAPI contract. No scope expansion or new runtime surface was introduced.

## Issues Encountered

- `npm run typecheck` was started after generation, but this execution environment ended the command at its 30-second ceiling without a completion result. It is not claimed as passing.
- No tests or browser automation ran, as required by the Phase 52 validation contract.

## Verification

- PASS: Scoped `trunk check` for all Task 1 and Task 2 backend files.
- PASS: `trunk check --force` for `0144_rom_scan_version_transitions.py`.
- PASS: `git diff --check` after the generated-contract update.
- PASS: Disposable local FastAPI app imported and emitted `/openapi.json`; the update route's 409 schema references `#/components/schemas/RomVersionConflictDetail`.
- PASS: `npm run generate` completed against `http://127.0.0.1:3344/openapi.json`.
- INCOMPLETE: `npm run typecheck` did not return before the execution environment's 30-second limit.

## Known Stubs

None.

## Next Phase Readiness

- Plan 52-06 can consume the typed `scan_replaced_version` payload and retain its user's selected candidate through one canonical refresh.
- The generated API surface includes Plan 52-03 and Plan 52-07 contracts as the serialized Phase 52 owner required.

## Self-Check: PASSED

- Confirmed the two new backend artifacts, generated conflict model, and summary exist.
- Confirmed task commits `dff40669b`, `18660193a`, and `af02a91ec` exist in Git history.

*Phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire*
*Completed: 2026-11-27*
