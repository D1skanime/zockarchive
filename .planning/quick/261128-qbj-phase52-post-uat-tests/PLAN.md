---
type: quick
id: 261128-qbj
slug: phase52-post-uat-tests
status: planned
job_id: 261127-4490
scope: post-uat-tests-only
product_code_changes: forbidden
files_modified:
  - backend/tests/conftest.py
  - backend/tests/handler/metadata/test_sony_serials.py
  - backend/tests/endpoints/roms/test_catalog_removal.py
  - backend/tests/endpoints/roms/test_rom.py
  - backend/tests/endpoints/test_download_manifests.py
  - frontend/src/v2/composables/useScanReplacementRecovery/index.test.ts
  - frontend/src/v2/composables/useClassicMatchUpdate/index.test.ts
  - frontend/src/v2/composables/useCatalogRemovalDialog/index.test.ts
  - frontend/src/v2/composables/useScanSelectionSummary/index.test.ts
  - frontend/src/v2/composables/useBrowserDownloadQueue/index.test.ts
  - frontend/src/v2/utils/covers.test.ts
must_haves:
  truths:
    - "Tests exercise accepted Phase 52 behavior directly through handlers, endpoints, composables, and pure functions."
    - "No test simulates mouse or click interaction, and no render snapshot is introduced."
    - "Tests cover successful paths, bounded retry/error paths, and state preservation for every Phase 52 scope area."
    - "Only test files and planning artifacts change."
---

# Quick Plan: Phase 52 Post-UAT Direct Behavior Tests

## Authorization and boundary

Human live UAT for job 261127-4490 is accepted. This is the authorized
post-UAT test pass. Product code is read-only for this task. If a production
defect is found, work stops and reports it rather than changing production
code.

## Classification and execution tasks

1. Add pure handler tests for compact, hyphenated, bracketed, mixed-case, and
   invalid PS3 serial terms, including platform and title-number pass-through.
2. Extend the catalog-removal endpoint tests for exact durable exclusion,
   clean no-exclusion removal, failed removal retention, and source/user-data
   safety.
3. Add direct version-conflict endpoint coverage for classified completed-scan
   replacement versus an ordinary competing stale write.
4. Extend manifest endpoint/delivery coverage for the one authorized standard
   ZIP attachment and bounded source/owner failure results.
5. Add composable tests for scan-replacement refresh, canonical-version
   matching, one retry with retained choice, and non-retryable/refresh errors.
6. Add composable tests for catalog-removal acknowledged-state reconciliation,
   failures, and scan selection count/all/partial labels.
7. Extend direct queue and cover-resolver tests for attachment-less refusal,
   one attachment handoff state, stable state-distinct ZA art, and real-cover
   resolver routing.

## Verification

Run only the named new and directly affected backend/frontend test files,
then scoped Trunk checks and frontend typecheck. Do not run a full suite,
browser click simulation, snapshot test, Storybook test, or product build.

## Storybook decision

This is ZA, not Team4S. The Team4S-only Storybook follow-up does not apply.
