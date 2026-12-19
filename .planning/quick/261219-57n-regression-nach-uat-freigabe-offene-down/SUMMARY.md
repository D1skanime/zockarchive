---
quick_id: 261219-57n
status: complete
job_id: 261218-2915
---

# Regression fixes after Live-UAT acceptance

## Result

- Updated focused frontend contracts for extracted API facades, the accepted
  browser-queue payload, locale baselines, and the non-lazy media assertion.
- Kept scanned component readiness and manifest category defaults valid for
  legacy rows, avoiding null values in required persistence columns.
- Made source-version reuse queries choose an explicit SQL join path and
  updated scanner and manifest fixtures to prepare evidence through the normal
  scanner-owned boundary.
- Adjusted test doubles for the current inventory and reusable-hash arguments.
  No accepted UI or download behavior changed.

## Verification

- Frontend: 50 focused tests passed and `npm run typecheck` passed.
- Backend: focused MariaDB runs passed for the 43 manifest endpoint tests,
  34 scan/socket cases, four media reconciliation cases, and the directly
  affected metadata, handler, folder, Windows, and model cases.
- Focused Trunk check passed with no new issues. Only the listed regression
  tests were run; no full suite was started locally.

## Documentation

No architecture documentation changed: the production change corrects existing
persistence defaults and an unambiguous SQL join, without changing a public
endpoint, lifecycle, or user-visible behavior.
