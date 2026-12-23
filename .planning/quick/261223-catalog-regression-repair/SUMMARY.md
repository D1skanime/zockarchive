---
id: 261223-catalog-regression-repair
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Regression repair summary

## Result

- Repaired all 29 newly failing frontend assertions without changing product
  behavior: the DLC tests now follow the extracted `PcDlcOverview` owner, the
  authority inventory covers that owner, the dialog test follows the existing
  save-on-clear contract, and the locale contract accepts the reviewed catalog
  translations in all 18 supported locales.
- Updated the single scan test fixture for the deliberately added final local
  catalog-link lookup. Its mocked durable ROM read now covers all three reads,
  preserving the assertion that automation waits until the final scan write.

## Verification

- `frontend`: the four reported Vitest files passed, 73 tests total.
- `backend`: the reported MariaDB test passed in the isolated Phase34 runner,
  1 test total, 0 failures.
- `git diff --check` passed.

## Scope

Only test contracts and GSD artifacts changed. No accepted runtime behavior,
appearance, data, containers, deployment configuration, or catalog fixtures
were changed. The full regression remains with ki-run.
