---
quick_id: 261219-57n
status: complete
job_id: 261218-2915
---

# Regression nach UAT-Freigabe: offene Download- und Scanner-Testverträge

## Scope

Correct only the post-acceptance regression failures reported by ki-run. Keep
the accepted download, handbook, scan, and queue behavior unchanged. Test
fixtures and source-location assertions follow the intentionally extracted API
facades; product fixes are limited to genuine persistence/default-contract
breaks.

## Plan

1. Repair focused frontend assertions for the API facades, accepted selection
   payload, extracted footer, and locale baseline hashes, then run only these
   four reported test files.
2. Reconcile scanner and manifest test fixtures with the persisted evidence and
   readiness contracts. Fix only product defaults that can write invalid state,
   then run the reported backend test modules through the isolated runner.
3. Record targeted evidence, update the quick-task state, inspect the intended
   diff, and commit the correction.

## Acceptance

- API-facade and localization tests retain their full contracts after intended
  module extraction and translated key additions.
- Scanner reconciliation never writes a null required readiness value.
- Manifest tests construct current, valid evidence instead of bypassing the
  approved evidence boundary.
- Only reported affected tests are run, not a complete suite.
