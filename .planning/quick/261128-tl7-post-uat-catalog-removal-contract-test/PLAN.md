---
type: quick
id: 261128-tl7
slug: post-uat-catalog-removal-contract-test
status: planned
job_id: 261127-4490
scope: post-uat-direct-tests-only
product_code_changes: forbidden
files_modified:
  - backend/tests/endpoints/roms/test_catalog_removal.py
must_haves:
  truths:
    - "The accepted items-only catalog-removal request contract rejects legacy rom_ids input."
    - "Existing source-delete and duplicate-id error assertions remain covered."
    - "Only test and planning artifacts change."
---

# Quick Plan: Post-UAT catalog-removal request contract test

## Scope

Human UAT is accepted. Add direct endpoint error-path coverage that rejects the
superseded `rom_ids` request shape, which previously caused stale callers to
expect a false success.

## Execution

1. Extend the existing malformed-payload parametrization with legacy
   `rom_ids` input, retaining the source-delete and duplicate-ID cases.
2. Run only the affected catalog-removal endpoint tests in isolated MariaDB,
   then scoped lint and whitespace checks.
3. Do not alter production code, run browser click tests, snapshots, or a full
   suite. Team4S Storybook work is not applicable to ZA.
