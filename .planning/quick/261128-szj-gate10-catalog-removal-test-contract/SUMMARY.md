---
id: 261128-szj
job_id: 261127-4490
status: complete
verification: targeted-gate10-catalog-removal-tests
---

# Quick task: Gate 10 catalog-removal test contract repair

## Cause and correction

- Five deterministic Gate 10 failures used the superseded `rom_ids` payload
  and therefore received the expected validation response for an invalid
  request.
- The legacy catalog-removal tests now submit typed `items` entries without
  weakening their committed-result or partial-failure assertions.
- The refresh-error test now replaces the callback captured by the registered
  route, so it proves post-commit reporting even when maintenance fails.
- The detached-state helper uses the same accepted request contract and keeps
  all lifecycle, content, permission, and masking assertions intact.

## Verification

- Isolated Phase 34 MariaDB run for
  `tests/endpoints/roms/test_rom.py` and `tests/endpoints/test_states.py`
  passed, 105 tests.
- Scoped Trunk check for both files passed.
- `git diff --check` passed.

## Runtime cleanup

- The prior Gate 10 stack was verified to be the same job's finished runner
  with no active pytest process, then only its three temporary containers and
  empty isolated network were removed. No volumes, product stacks, or foreign
  resources were changed.
- The targeted Phase 34 harness removed its own temporary network afterwards.
