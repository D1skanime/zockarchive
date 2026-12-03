---
type: quick
id: 261203-mzc
slug: post-uat-download-flow-tests
status: complete
job_id: 261203-eb68
phase_dir: .planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh
---

# Post-UAT tests for PS3 matching and shared download flow

## Scope

Add tests only for accepted Phase-57 behavior. Product code, generated API
types, runtime data, and provider configuration remain unchanged.

## Coverage

1. Exercise the authorized manifest endpoint with a small existing PS3 source
   that becomes eligible only after a verified 21-member inventory.
2. Exercise the Game Download composable directly for a preparable server
   capability, archive-set load success, and its controlled error state.
3. Re-run only these new tests and their directly affected endpoint, metadata,
   folder-download, and composable test files, plus scoped lint/type checks.

## Storybook

No new base or composed component is introduced or converted by this test-only
task. The existing FilesTab stories from post-UAT quick `261203-m3e` remain
the applicable coverage.
