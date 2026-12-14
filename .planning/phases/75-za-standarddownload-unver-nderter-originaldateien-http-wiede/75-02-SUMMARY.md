---
phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede
plan: "02"
subsystem: downloads
tags: [fastapi, http, rfc9110, range-requests]
requires:
  - phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede
    plan: "01"
    provides: Immutable member evidence and protected manifest ownership
provides:
  - Stable session-authorized original-file URLs
  - Version-bound strong ETag and single-range delivery
  - German standard-download operation boundaries
affects: [native-browser-downloads, root-uat]
tech-stack:
  added: []
  patterns: [strong representation validators, bounded verified range streams]
key-files:
  created: [docs/DOWNLOAD_OPERATIONS.md]
  modified:
    - backend/endpoints/download_manifests.py
    - backend/endpoints/download_manifest_serialization.py
    - backend/handler/download_manifest_delivery.py
    - backend/handler/filesystem/download_manifest_plan.py
    - docs/BACKEND_ARCHITECTURE.md
decisions:
  - "Native standard downloads use the member URL without a script-supplied If-Match header."
  - "New manifest plans retain one entry per original file; old raw-part URLs remain enhanced-mode compatibility only."
metrics:
  duration: 35min
  completed: 2026-12-14
---

# Phase 75 Plan 02: Native Original-HTTP-Vertrag Summary

**Sitzungsberechtigte Originaldatei-URLs liefern genau eine unveränderte Datei mit versionsgebundenem HTTP-Range-Vertrag.**

## Accomplishments

- Replaced the JavaScript-only `If-Match` requirement on original member delivery with a stable, session-authorized member URL.
- Added strong member ETag, `Accept-Ranges`, exact range headers, `If-Match`, `If-Range`, 200/206/416 behavior and matching HEAD metadata.
- Changed new manifest plans to create one full original-file entry, including files larger than 4 GiB. Persisted raw-part links remain only for frozen enhanced-mode compatibility.
- Documented source verification, native-browser resume, authorization and directory limitations in German.

## Task Commits

1. **Task 1: Native original-file HTTP representation** - `6c120a2a8`
2. **Task 2: Operations and architecture documentation** - `44ff06eed`

## Verification

- Passed: backend `compileall` for endpoints, handlers and models with temporary bytecode storage.
- Passed: focused Trunk checks for changed backend files and documentation.
- Passed: `git diff --check`.
- Passed: frontend production build.
- Not passed: frontend typecheck. It remains blocked only by pre-existing fixture/test-source drift in `src/stores/scanning.ts`, `useBrowserDownloadQueue/index.test.ts` and `useScanLifecycle/index.test.ts`; no test or fixture was changed before Root UAT.
- Not run: tests, test suites, browser automation, Docker, external services or provider requests.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Correctness] New standard plans no longer split large originals into ZA raw parts.**
- **Found during:** Task 1 implementation.
- **Issue:** The adopted plan builder still produced raw part entries above its former threshold, contradicting the required one-original-file standard mode.
- **Fix:** Published one complete original entry per new source member and retained old raw-part delivery only for persisted enhanced compatibility entries.
- **Files modified:** `backend/handler/filesystem/download_manifest_plan.py`, `backend/endpoints/download_manifest_serialization.py`
- **Commit:** `6c120a2a8`

## Known Stubs

None.

## Self-Check: PASSED

Both task commits are present and all listed code and documentation files exist.
