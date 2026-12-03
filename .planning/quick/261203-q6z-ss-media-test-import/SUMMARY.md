---
quick_task: 261203-q6z
title: "Repair ScreenScraper media test import after extraction"
status: complete
completed: 2026-12-03
job_id: "261203-eb68"
phase_dir: ".planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh"
files_modified:
  - backend/tests/handler/metadata/test_ss_handler.py
  - .planning/quick/261203-q6z-ss-media-test-import/PLAN.md
  - .planning/quick/261203-q6z-ss-media-test-import/SUMMARY.md
  - .planning/STATE.md
---

# Quick Task 261203-q6z: Repair ScreenScraper media test import after extraction

## Repair

- Moved direct media-helper test imports to `ss_media`.
- Retargeted metadata-mapping, scan-state, media-resource, configuration, and
  reporting test doubles to their owning extracted modules.
- Kept the description-only protection intact: it still raises if the actual
  metadata mapper attempts media extraction.

## Verification

- Scoped `trunk fmt`, scoped `trunk check`, and `git diff --check` passed.
- `uv run python backend/tools/phase34.py backend --dialect mariadb --timeout 300 tests/handler/metadata/test_ss_handler.py -q` passed. Disposable cleanup and source-immutability checks passed.

Only tests and GSD artifacts changed. No runtime code, production data,
provider configuration, browser harness, release, merge, push, or full suite
changed or ran.
