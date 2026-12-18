---
quick_id: 261218-lwp
job_id: 261218-2915
phase: 77
scope: handbook-projection-and-queue-accessibility
---

# Quick plan: handbook projection and queue accessibility

1. Trace the persisted manifest category into the Media handbook projection and
   make its catalog-relative path resolution match the scanner and write route.
   The original source PDF remains untouched and clearing an override only
   clears that durable category.
2. Tighten the already changed queue controls: accessible names for icon-only
   actions, the product label for unassigned files, and an unbreakable
   number-unit size display on tablet.
3. Update architecture documentation for the catalog-manual projection and run
   targeted static verification only. Root performs authenticated browser UAT.

## Verification

- backend Python compilation
- frontend typecheck and production build
- locale parity and sorting if translations change
- `git diff --check`
- No new tests and no test suite before Live-UAT.
