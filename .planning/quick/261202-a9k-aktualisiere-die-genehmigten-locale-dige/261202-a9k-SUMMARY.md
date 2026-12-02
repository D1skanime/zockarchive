---
quick_task: 261202-a9k
title: "Repair Phase 55 locale digest regression"
status: complete
completed: 2026-12-02
job_id: "261201-9250"
phase_dir: ".planning/phases/55-za-wiederholte-katalogentfernung-medienbereinigung-und-katal"
files_modified:
  - frontend/src/v2/config/__tests__/media-locales.baseline.json
  - .planning/quick/261202-a9k-aktualisiere-die-genehmigten-locale-dige/261202-a9k-PLAN.md
  - .planning/quick/261202-a9k-aktualisiere-die-genehmigten-locale-dige/261202-a9k-SUMMARY.md
  - .planning/STATE.md
---

# Quick Task 261202-a9k: Repair Phase 55 locale digest regression

## Cause and Repair

The Phase 55 download-description update correctly changed one `rom` value in
every supported locale. `project-locales.test.ts` intentionally compares each
complete normalized locale namespace with explicit approved digests. Its
`media-locales.baseline.json` still contained the pre-change `rom` digests,
causing all eighteen locale cases to fail.

The baseline now contains the exact digests computed from the committed
localized values. The assertions and their full-namespace protection remain
unchanged. No runtime code or locale text changed in this repair.

## Verification

- `cd frontend && npm run test -- src/v2/config/project-locales.test.ts`
  passed: 21 tests.
- `cd frontend && python3 src/locales/check_i18n_locales.py` passed.
- `cd frontend && python3 src/locales/check_i18n_sorted.py` passed.
- `trunk fmt` and `trunk check` passed for the changed baseline file.

## Scope

Only the direct regression-test baseline and GSD quick-task state changed. No
full test suite ran.
