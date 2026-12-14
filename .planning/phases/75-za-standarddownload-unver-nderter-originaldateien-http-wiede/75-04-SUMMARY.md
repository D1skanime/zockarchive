---
phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede
plan: "04"
subsystem: downloads
tags: [uat, docker-compose, synthetic-fixture, documentation]
requires:
  - phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede
    plan: "03"
    provides: Truthful native standard-download projection
provides:
  - Retained synthetic-only Root UAT target
  - Honest static readiness and browser-UAT boundaries
affects: [root-uat, download-operations]
tech-stack:
  added: []
  patterns: [read-only synthetic source, lazy provider registry]
key-files:
  created:
    - backend/tools/phase75_standard_download_uat_fixture.py
    - .planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede/75-VERIFICATION.md
    - .planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede/75-UAT.md
  modified:
    - backend/docker-compose.pc-integration-test.yml
    - backend/handler/metadata/__init__.py
    - backend/handler/metadata/gamelist_handler.py
    - docs/DOWNLOAD_OPERATIONS.md
decisions:
  - "The UAT stack uses normal setup and scan rather than a direct database seed."
  - "Browser-specific behavior remains exclusively Root UAT evidence."
metrics:
  duration: 50min
  completed: 2026-12-14
---

# Phase 75 Plan 04: Isolierte Standarddownload-UAT Summary

**Ein erreichbares, getrenntes synthetisches UAT-Ziel mit read-only Quelle ist vorbereitet, ohne Browser- oder Testbehauptungen.**

## Accomplishments

- Prepared `za75-download-261214-67de` with separate database and queue,
  read-only synthetic originals, and a retained job-local fixture path.
- Wrote the Root handoff with the local URL, exact browser-only checks, visible
  UI comparison scope, and unperformed limits.
- Fixed the UAT-start blocking metadata/filesystem import cycle through lazy
  provider and storage resolution.
- Updated standard-download operations to explain UAT source limits and the
  post-acceptance-only test and Storybook boundary.

## Task Commits

1. **Task 1: Isolated fixture and startup readiness** - `fc82efb99`
2. **Task 2: Technical verification and Root UAT handoff** - pending metadata commit

## Verification

- Passed: isolated stack heartbeat, HTTP 200.
- Passed: backend compilation, scoped Trunk checks and diff whitespace check.
- Passed: frontend production build, with existing CSS, chunk-size and dependency warnings.
- Not passed: frontend typecheck, restricted to the known scan and test-fixture schema drift. It was not changed before UAT.
- Not run: tests, browser inspection, browser installation, external providers, NAS or production resources.
- Full `trunk check` returned an internal Trunk error; focused checks for all changed runtime and operations files passed.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - UAT startup] Resolved the metadata/filesystem import cycle.**
- **Found during:** Task 1 stack readiness.
- **Issue:** Uvicorn reload could not import the app because the eager metadata registry re-entered the partially initialized filesystem package.
- **Fix:** Deferred registry singleton construction and Gamelist filesystem access until runtime use.
- **Files modified:** `backend/handler/metadata/__init__.py`, `backend/handler/metadata/gamelist_handler.py`.
- **Commit:** `fc82efb99`.

## Known Stubs

None. The sparse file intentionally omits a precomputed SHA-256 so setup does
not claim a 4+ GiB source digest as a 120-GB transfer result.

## Self-Check: PASSED

The fixture tool, UAT guide, verification record and Task 1 commit exist. The
isolated Compose project and job-local fixture remain retained for Root UAT.
