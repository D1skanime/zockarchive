---
id: 261128-tl7
job_id: 261127-4490
status: complete
verification: targeted-post-uat-catalog-removal-contract
---

# Quick task: Post-UAT catalog-removal request contract test

## Coverage added

- The endpoint's malformed-payload cases now explicitly include the
  superseded `rom_ids` request shape.
- The test confirms it receives the contractual 422 response while preserving
  the existing source-delete and duplicate-ID rejection cases.

## Verification

- Isolated Phase 34 MariaDB run for
  `tests/endpoints/roms/test_catalog_removal.py` passed, 14 tests.
- Scoped Trunk check passed.
- `git diff --check` passed.

## Scope

Only a backend test and GSD artifacts changed. ZA has no Team4S Storybook
follow-up, and the direct endpoint test is the applicable verification method.
