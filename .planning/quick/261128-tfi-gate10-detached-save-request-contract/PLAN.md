---
type: quick
id: 261128-tfi
slug: gate10-detached-save-request-contract
status: planned
job_id: 261127-4490
scope: test-contract-repair
product_code_changes: forbidden
files_modified:
  - backend/tests/endpoints/test_saves.py
must_haves:
  truths:
    - "Detached save lifecycle tests use the accepted CatalogRemovalRequest.items payload."
    - "Save lifecycle, visibility, download, and retained-data assertions remain unchanged."
    - "No other successful remove-from-catalog test call uses superseded rom_ids."
---

# Quick Plan: Gate 10 detached-save request contract repair

## Cause

The detached-save helper still used the superseded `rom_ids` request shape,
which is rejected by the accepted catalog-removal request model.

## Execution

1. Change only the helper's successful request to a typed `items` payload.
2. Audit all backend test requests to this endpoint and preserve intentional
   invalid-payload tests.
3. Run only the detached-save endpoint file in the isolated MariaDB harness,
   then scoped lint and whitespace checks. No browser or full-suite run is
   applicable to this backend helper.
