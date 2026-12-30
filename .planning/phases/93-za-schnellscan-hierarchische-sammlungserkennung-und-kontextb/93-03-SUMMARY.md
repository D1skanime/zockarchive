---
phase: 93
plan: "03"
subsystem: scanner-inventory
tags: [bounded-inventory, storage-mapping, folder-classification]
requires: ["93-01", "93-02"]
provides: ["mapping-bound inventory checkpoints", "conservative local folder classification", "advisory candidate pages"]
affects: ["93-04", "93-05"]
tech-stack:
  added: []
  patterns: ["bounded database pages", "revalidation before reuse"]
key-files:
  created: ["backend/handler/scan_folder_inventory.py", "backend/handler/scan_folder_inventory_results.py", "backend/models/scan_folder_inventory.py"]
  modified: ["docs/BACKEND_ARCHITECTURE.md"]
key-decisions:
  - "Completed inventory pages remain advisory until the scanner performs a publication fence."
  - "Decision changes invalidate mapping-bound inventory conservatively."
  - "Unresolved or overlapping groups never authorize reconciliation."
completed: 2026-12-30
---

# Phase 93 Plan 03: Hierarchy inventory summary

The mapping-bound inventory persists bounded traversal, classification, directory decisions and freshness coverage, and returns advisory paginated candidates.

## Implementation

- Resumable inventory uses binding/revision checks, principal-scoped capabilities, per-call budgets, expiry, a shared quota and bounded cleanup. Incomplete, changed or unreadable evidence cannot be marked complete.
- Cartridge candidates, guarded PS3 and PC groups, and descriptor references are classified conservatively. Separate fully observed descriptor groups have explicit `grouped` candidates; overlapping groups remain unresolved.
- Locally confirmed folder choices are reused only after fresh evidence. A staged directory choice is activated after subtree coverage, and decision events invalidate inventory snapshots conservatively.
- Candidate pages identify unchanged evidence against a validated baseline. Source mutation can still happen after coverage; pages explicitly require a publication revalidation fence.
- Architecture documentation describes the contract and its limits.

## Checks performed

- Python compilation of the changed inventory modules and models, `git diff --check`, and targeted Trunk checks: passed; last code check covered 13 inventory-related files at `87eabe5ad`.
- Isolated in-memory SQLite migration of revisions 0200–0202, including pending-choice and decision-watermark fields: passed.
- Isolated synthetic checks exercised bounded nested GB listings, descriptor references, unsafe paths, PC and PS3 protection, quota and baseline handling; additional checks covered staged folder choices, revoked candidate choices, disjoint descriptor groups and overlap rejection.
- No new permanent tests, full suites, browser, NAS, provider requests, or production scans were run.

## Integration boundaries and unverified cases

- Plan 04 must connect the existing scanner, identity and reconciliation flows, enforce the publication fence, and explicitly handle or reject the `grouped` candidate and its `grouped_source_files`. This summary does not claim preview/scan integration or end-to-end behavior.
- Plan 05 owns the user-facing review flow and its required stories. Reviews and stored choices are backend services at this point.
- Automatic independent cartridge classification uses the existing GB/GBC/GBA allowlist. Other formats without qualified grouping evidence remain conservative rather than being split by extension alone.
- A decision event currently invalidates the entire mapping-bound snapshot; this is safe but can forgo reuse of unrelated previous results.
- Concurrent source mutation is not an atomic filesystem snapshot. Full dev UAT, large-scale behavior and final regression remain unverified.

## Commits

The implementation spans `3a63230a4` through `87eabe5ad` on the job branch, including staged decisions (`e1d5e8880`, `3cdbd2118`), descriptor groups (`69c5e6eca`) and decision invalidation (`56e03134c`).

## Self-Check: PASSED

The referenced inventory service, candidate service, model and documentation exist; the cited commits exist on the job branch. The orchestrator owns the wave report, Storybook counter and shared phase-state updates.
