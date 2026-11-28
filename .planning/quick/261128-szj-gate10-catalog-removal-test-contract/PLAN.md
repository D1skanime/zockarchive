---
type: quick
id: 261128-szj
slug: gate10-catalog-removal-test-contract
status: planned
job_id: 261127-4490
scope: test-contract-repair
product_code_changes: forbidden
files_modified:
  - backend/tests/endpoints/roms/test_rom.py
  - backend/tests/endpoints/test_states.py
must_haves:
  truths:
    - "Legacy endpoint tests submit CatalogRemovalRequest.items with per-ROM options."
    - "The refresh-failure test replaces the registered callback seam and retains its post-commit assertion."
    - "Detached state lifecycle coverage keeps its download, ownership, and masking assertions."
---

# Quick Plan: Gate 10 catalog-removal test contract repair

## Cause

Five deterministic Gate 10 failures submit the superseded `rom_ids` request
shape. The accepted catalog-removal API now requires `items`, whose entries
carry `rom_id` and optionally `exclude_from_future_scans`.

## Execution

1. Update the three legacy catalog-removal requests in `test_rom.py` and the
   detached-state helper in `test_states.py` to the current typed request.
2. Rebind the refresh-failure test to the callback captured by the registered
   route, preserving the assertion that an already committed removal reports
   success even when refresh maintenance fails.
3. Run only these two files against the isolated MariaDB harness, then scoped
   lint/type checks. Do not run a full suite or alter the accepted API.
