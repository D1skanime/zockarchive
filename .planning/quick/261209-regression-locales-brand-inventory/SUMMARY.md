---
quick_id: 261209-regression-locales-brand-inventory
status: complete
date: 2026-12-09
---

# Repair focused frontend regression contracts

## Implementation

- Updated the 18 approved normalized `rom` digests for the four translated,
  already-shipped Hero-focus editor messages. The full-message digest contract
  remains strict for keys and all non-brand semantics.
- Supplied the navigation's current `useRoute` dependency to the existing
  brand-consumer contract, retaining its one localized accessible home-link
  check.
- Classified the persisted Hero-focus endpoint as an allowed database write in
  the closed mutation inventory, with a focused route classification fixture.

## Verification

- `npm exec vitest run src/v2/components/shared/ProjectBrand.test.ts src/v2/config/project-locales.test.ts src/v2/sourceMutationInventory.test.ts` passed, 59 tests.
- `npm run typecheck`, targeted `trunk check`, and `git diff --check` passed.
- No full suite, product code, browser automation, external provider, data or
  media mutation, Docker action, merge, push, or release ran.
