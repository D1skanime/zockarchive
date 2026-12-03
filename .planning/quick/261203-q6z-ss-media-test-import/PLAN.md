---
quick_task: 261203-q6z
title: "Repair ScreenScraper media test import after extraction"
status: complete
job_id: "261203-eb68"
phase_dir: ".planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh"
files_modified:
  - backend/tests/handler/metadata/test_ss_handler.py
  - .planning/STATE.md
autonomous: true
---

# Quick Task 261203-q6z: Repair ScreenScraper media test import after extraction

## Cause

ScreenScraper media extraction now belongs to the focused `ss_media` module.
The former provider facade does not export that internal helper, while its
metadata mapper remains the actual consumer during a full metadata path.

## Tasks

1. Import the media helper directly from its owning module.
2. Retarget description-only negative test doubles to the metadata mapper that
   would otherwise invoke media extraction.
3. Run only the affected ScreenScraper handler test and scoped linting.

## Acceptance Criteria

- The direct media tests exercise their owning module.
- Description-only tests still fail if media extraction is attempted.
- No runtime code, production data, provider configuration, release, merge, or
  full suite changes.
