---
quick_task: 261203-mzc
status: complete
job_id: 261203-eb68
phase_dir: .planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh
completed: 2026-12-03
---

# Post-UAT download flow tests

## Added coverage

- The manifest endpoint now has a direct contract for a persisted 2.83 GB PS3
  folder source: the authorized preparation can publish 21 verified members,
  after which `prepare_only` succeeds. The test never estimates members from
  the source size.
- The existing manifest test double now supplies the complete transfer-evidence
  contract. Its missing-inventory and conditional-delivery expectations follow
  the current endpoint arguments.
- `useGameDownloadDetails` directly covers a preparable capability with no
  invented members, verified archive-set loading, and the controlled
  archive-set error state. No clicks, snapshots, or browser automation are
  used.

## Storybook

No base or composed component was created or converted in this test-only task.
The existing FilesTab stories added by `261203-m3e` remain applicable. No
product CSS changed.

## Verification

- Disposable focused backend run: 74 passed.
- Focused Vitest run: 7 passed.
- Scoped Trunk check passed after formatting the new test file.

Only tests and GSD artifacts changed. No product code, provider, production
data, browser harness, merge, release, or push action was performed.
