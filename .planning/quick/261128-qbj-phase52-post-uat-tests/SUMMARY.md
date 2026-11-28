---
id: 261128-qbj
job_id: 261127-4490
status: complete
verification: targeted-post-uat-tests
---

# Quick task: Phase 52 post-UAT direct behavior tests

## Coverage added or updated

- PS3 serial preparation covers official compact, hyphenated, bracketed, and
  mixed-case serials, platform gating, title-number pass-through, and invalid
  or serial-only terms.
- Catalog removal covers the typed item request, durable exact exclusion,
  clean no-exclusion removal, failure retention, retained user data, and
  source safety. The global test reset now removes the new exclusion records
  before their platform parents.
- Scan-version conflict coverage distinguishes the one completed-scan retry
  classification from a running or superseded transition.
- Standard folder delivery verifies its sole attachment URL and endpoint
  delegation while retaining the established manifest transfer error tests.
- Direct composable tests cover canonical refresh/retry, navigation-away and
  refresh failures, acknowledged catalog reconciliation, durable-exclusion
  retry retention, and scan all/partial/empty selection labels.
- Queue tests cover one standard attachment handoff and attachment-less
  refusal without queue mutation. Placeholder tests verify deterministic,
  state-distinct ZA glass art with the token-derived palette.

## Verification

- `frontend/npm run typecheck` passed.
- The six named frontend test files passed, 29 tests total.
- The isolated Phase 34 MariaDB harness passed the directly affected catalog
  removal and version-conflict files after their final test-only changes.
- The preceding isolated targeted backend run passed the serial and manifest
  files and the then-current catalog/version files; follow-up runs corrected
  only stale test seams introduced by extracted production owners.
- Scoped Trunk on all eleven changed test files passed. `git diff --check`
  passed.
- No production file, browser click simulation, render snapshot, full suite,
  Storybook story, or Team4S asset was changed or run.

## Storybook decision

This is a ZA task. The requested Team4S-only Storybook follow-up is not
applicable.
