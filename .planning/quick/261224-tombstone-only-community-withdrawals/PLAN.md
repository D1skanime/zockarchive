---
status: in_progress
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Tombstone-only community withdrawals

## Scope

Restrict local and cross-package community-evidence withdrawal projections to
records explicitly marked `tombstoned`. A `conflicted` record remains excluded
from suggestions but cannot suppress active evidence.

## Steps

1. Add the tombstone predicate to the active generation's local withdrawal
   keys and to the global semantic-withdrawal projection.
2. State the effective withdrawal boundary in the catalog documentation.
3. Run focused compilation, scoped Trunk, and whitespace-diff validation.

## Documentation

`docs/METADATA_CATALOG.md` records that conflicts do not create withdrawal
suppression.
