---
quick_task: 261203-o4i
title: "Repair post-UAT regression test contracts"
status: complete
completed: 2026-12-03
job_id: "261203-eb68"
phase_dir: ".planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh"
files_modified:
  - frontend/src/v2/composables/useGameDownloadDetails/index.test.ts
  - frontend/src/v2/config/__tests__/media-locales.baseline.json
  - backend/tests/handler/test_media_download_transport.py
  - backend/tests/integration/test_mapped_scan.py
  - .planning/quick/261203-o4i-regression-test-contracts/PLAN.md
  - .planning/quick/261203-o4i-regression-test-contracts/SUMMARY.md
  - .planning/STATE.md
---

# Quick Task 261203-o4i: Repair post-UAT regression test contracts

## Repair

- Completed the composable fixture with the required generated
  `PcComponentSchema` transfer fields, while retaining its verified-folder
  behavior.
- Updated only the explicit German `rom` digest in the existing locale baseline
  for the accepted `Hauptordner` wording. The full-namespace assertion remains
  unchanged.
- Retargeted scanner transport test doubles to the extracted secondary-provider
  and identification-media modules that own those calls.
- Replaced the stale source-text assertion with a runtime assertion that the
  scan facade exposes a mapping command compatible with the canonical command
  contract.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run test -- --run src/v2/config/project-locales.test.ts src/v2/composables/useGameDownloadDetails/index.test.ts` passed, 24 tests.
- `uv run python backend/tools/phase34.py backend --dialect mariadb --timeout 300 tests/handler/test_media_download_transport.py tests/integration/test_mapped_scan.py -q` passed. Its disposable cleanup and source-immutability check also passed.
- Scoped `trunk fmt`, scoped `trunk check`, and `git diff --check` passed.

No runtime code, generated API contract, production data, provider configuration,
browser harness, release, merge, or push changed. No full test suite was run.
