---
id: 261128-tfi
job_id: 261127-4490
status: complete
verification: targeted-gate10-detached-save-tests
---

# Quick task: Gate 10 detached-save request contract repair

## Correction

- The detached-save helper now sends the accepted `items` request payload to
  catalog removal.
- Save lifecycle, visibility, download, retained identity, and masking
  assertions are unchanged.
- A complete backend-test audit found no remaining endpoint call that pairs
  `remove-from-catalog` with a successful legacy `rom_ids` request.

## Verification

- Isolated Phase 34 MariaDB run for `tests/endpoints/test_saves.py` passed,
  98 tests.
- Scoped Trunk check passed.
- `git diff --check` passed.

## Scope

This is a backend endpoint test-helper correction. Browser interaction is not
applicable under the project's browser-verification policy.
