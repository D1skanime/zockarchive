---
quick_task: 261203-p69
title: "Repair extraction test seams from full regression"
status: complete
completed: 2026-12-03
job_id: "261203-eb68"
phase_dir: ".planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh"
files_modified:
  - backend/tests/handler/test_scan_description_integration.py
  - backend/tests/handler/test_scan_media_publication.py
  - backend/tests/integration/test_legacy_migration.py
  - .planning/quick/261203-p69-extraction-test-seams/PLAN.md
  - .planning/quick/261203-p69-extraction-test-seams/SUMMARY.md
  - .planning/STATE.md
---

# Quick Task 261203-p69: Repair extraction test seams from full regression

## Repair

- Scanner-description tests now patch the pipeline, provider, finalization, and
  automation modules that own the exercised behavior.
- Media-publication tests select the owning primary or secondary provider module
  and patch special-media preferences at the identification-media boundary.
- The legacy-migration contract now inspects the mapping executor where SCAN
  storage access is actually opened.

## Verification

- Scoped `trunk fmt`, scoped `trunk check`, and `git diff --check` passed.
- `uv run python backend/tools/phase34.py backend --dialect mariadb --timeout 300 tests/handler/test_scan_description_integration.py tests/handler/test_scan_media_publication.py tests/integration/test_legacy_migration.py -q` passed. Disposable cleanup and source-immutability checks passed.

Only tests and GSD artifacts changed. No runtime code, production data,
provider configuration, browser harness, release, merge, push, or full suite
changed or ran.
