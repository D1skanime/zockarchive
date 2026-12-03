---
quick_task: 261203-o4i
title: "Repair post-UAT regression test contracts"
status: complete
job_id: "261203-eb68"
phase_dir: ".planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh"
files_modified:
  - frontend/src/v2/composables/useGameDownloadDetails/index.test.ts
  - frontend/src/v2/config/__tests__/media-locales.baseline.json
  - backend/tests/handler/test_media_download_transport.py
  - backend/tests/integration/test_mapped_scan.py
  - .planning/STATE.md
autonomous: true
---

# Quick Task 261203-o4i: Repair post-UAT regression test contracts

## Cause

The accepted runtime extraction split the scan facade from the secondary
provider implementation. Two tests still target the pre-extraction module
internals or inspect its former class declaration. The new composable fixture
also omits required generated component fields. Finally, the locale digest
baseline predates the approved German `Hauptordner` wording.

## Tasks

1. Complete the generated component fixture without changing its behavioral
   intent.
2. Record the digest of the approved German `rom` namespace in the existing
   explicit media baseline.
3. Retarget backend monkeypatches to the module that owns the provider
   adapters and assert the scan facade's runtime mapping-command export.
4. Run only the affected frontend typecheck, focused frontend tests, focused
   backend test files, and scoped formatting/lint checks.

## Acceptance Criteria

- Tests validate runtime contracts rather than the previous file layout.
- The locale guard remains exact for every namespace and locale.
- No product code, generated API files, production data, release, or full test
  suite is changed or run.
