---
quick_id: 261209-regression-locales-brand-inventory
type: execute
wave: 1
depends_on: []
files_modified:
  - frontend/src/v2/components/shared/ProjectBrand.test.ts
  - frontend/src/v2/config/project-locales.test.ts
  - frontend/src/v2/sourceMutationInventory.test.ts
  - .planning/quick/261209-regression-locales-brand-inventory/SUMMARY.md
  - .planning/STATE.md
autonomous: true
---

# Quick Task Plan: Repair focused frontend regression contracts

## Scope

Correct the three failing regression contracts against the already accepted
Hero implementation. The production implementation remains unchanged.

## Steps

1. Refresh the approved normalized `rom` digest inventory for all 18 locales.
   The inventory must include the four existing, translated Hero-focus editor
   messages while continuing to fail on any later semantic change.
2. Provide the current route dependency to the navigation brand consumer test,
   then preserve its single localized home-link assertion.
3. Classify the persisted Hero-focus `PUT` endpoint as an allowed database
   write in the closed mutation inventory and add an explicit focused fixture.
4. Run only the three failing Vitest files and applicable non-suite static
   checks. Record the evidence, update state, and commit atomically.

## Acceptance

- All 20 identified failures pass through the three directly affected files.
- Locale semantics, navigation accessibility, and mutation inventory coverage
  remain strict rather than being removed or broadened.
- No product code, media, runtime data, or full test suite changes.
