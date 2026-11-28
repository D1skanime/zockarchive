---
type: quick
id: 261128-sgg
slug: phase52-source-kind-post-uat-tests
status: planned
job_id: 261127-4490
scope: post-uat-tests-only
product_code_changes: forbidden
files_modified:
  - frontend/src/v2/composables/useBrowserDownloadQueue/index.test.ts
must_haves:
  truths:
    - "A true one-member file source remains a direct browser handoff even when an attachment URL is absent."
    - "Folder-source ZIP selection and empty-selection refusal remain covered by direct composable tests."
    - "Only test and planning artifacts change."
---

# Quick Plan: Post-UAT source-kind direct delivery test

## Scope

The human has accepted live UAT for job 261127-4490. Add one direct
composable test for the accepted standard-download contract introduced by the
source-kind distinction. Production code is read-only in this quick task.

## Execution

1. Verify a true single-file manifest with no attachment handoff uses its
   original authorized member URL, records the browser handoff, and creates no
   enhanced transfer session.
2. Retain the adjacent direct tests for one selected folder member, multiple
   folder members, and no selected members as the contrasting contract cases.
3. Run only this affected Vitest file, frontend typecheck, scoped Trunk, and
   whitespace verification. Do not run browser interaction tests or a full
   suite.

## Storybook decision

This is a ZA task. The Team4S-only Storybook follow-up does not apply.
