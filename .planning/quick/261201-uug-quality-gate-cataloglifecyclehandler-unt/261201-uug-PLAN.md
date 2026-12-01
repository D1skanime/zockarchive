---
quick_task: 261201-uug
title: "Reduce CatalogLifecycleHandler below the 450-line limit"
status: planned
job_id: "261201-9250"
phase_dir: ".planning/phases/55-za-wiederholte-katalogentfernung-medienbereinigung-und-katal"
files_modified:
  - backend/handler/database/catalog_cleanup_intents.py
  - backend/handler/database/catalog_lifecycle_handler.py
  - .planning/quick/261201-uug-quality-gate-cataloglifecyclehandler-unt/261201-uug-SUMMARY.md
  - .planning/STATE.md
---

# Quick Task 261201-uug: Reduce catalog lifecycle handler size

## Cause

The Phase 55 generation-key addition grew `catalog_lifecycle_handler.py` from
450 to 468 lines, exceeding the repository's 450-line quality-gate limit.

## Tasks

1. Extract the coherent cleanup-intent identity primitive and its claimed-work
   transport value into a focused database helper module.
2. Keep `CatalogLifecycleHandler` as the lifecycle transaction owner and
   preserve key format, claim lease/version fencing, and public behavior.
3. Confirm the handler is at or below 450 lines, run targeted static linting,
   write the Quick summary, and update STATE.

## Verification

- `wc -l backend/handler/database/catalog_lifecycle_handler.py` is at most 450.
- `trunk fmt` and `trunk check` pass for both changed Python modules.
- `git diff --check` passes.

## Boundaries

No product behavior, schema, test, Docker resource, or release state changes.
Do not add or run automated tests before live UAT.
