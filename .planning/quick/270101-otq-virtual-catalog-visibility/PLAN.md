---
phase: 95
plan: quick-virtual-catalog-visibility
type: execute
autonomous: true
---

# Restrict virtual collection aggregation

Ensure the dormant public catalog policy applies before a virtual collection's
three-member threshold, identifiers, membership and covers. Apply per-user
hidden ROMs and platforms after the catalog group threshold; cover selection
uses catalog visibility only, preserving the existing caller-specific behavior. Preserve the
unrestricted view path and both closed guards. Inspect real callers, document
the contract, and verify with small isolated data without adding permanent tests.

1. Apply the predicate to group eligibility, membership and cover selection.
2. Run focused isolated checks and document outcomes and affected contracts.
