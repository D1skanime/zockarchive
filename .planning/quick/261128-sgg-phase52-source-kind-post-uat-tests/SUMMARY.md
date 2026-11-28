---
id: 261128-sgg
job_id: 261127-4490
status: complete
verification: targeted-post-uat-source-kind-test
---

# Quick task: Post-UAT source-kind direct delivery test

## Coverage added

- A true one-member file source without a `standard_delivery` attachment
  still hands its authorized member URL directly to the browser.
- The test asserts that the queue records the one browser handoff and does not
  create an enhanced transfer session.
- Adjacent direct composable cases continue to cover one selected folder file
  as a ZIP, multi-file folder delivery, and an empty selection refusal.

## Verification

- `npm run test -- --run src/v2/composables/useBrowserDownloadQueue/index.test.ts`
  passed, 17 tests.
- `npm run typecheck` passed.
- Scoped Trunk check for the changed test passed.
- `git diff --check` passed.

## Scope

Only a test file and GSD planning artifacts changed. This ZA task has no
Team4S components, so no Storybook story is required.
