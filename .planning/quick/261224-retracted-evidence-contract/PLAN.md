---
status: in_progress
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Tombstone-only retraction DTO contract

## Scope

Reject a `retracted_evidence_key` unless its schema-2 evidence record is
explicitly `tombstoned`. This makes a conflict record's lifecycle state and
portable withdrawal request unambiguous before catalog staging.

## Steps

1. Narrow the package DTO invariant to the tombstone state.
2. Describe the rejected inert conflict combination in catalog and backend
   architecture documentation.
3. Run focused compilation, scoped Trunk, and whitespace-diff validation.

## Documentation

`docs/METADATA_CATALOG.md` and `docs/BACKEND_ARCHITECTURE.md` describe the
portable retraction boundary.
