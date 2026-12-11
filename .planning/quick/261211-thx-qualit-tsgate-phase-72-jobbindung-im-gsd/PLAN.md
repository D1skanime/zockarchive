---
quick_id: 261211-thx
status: in_progress
---

# Quick Task 261211-thx: Explicit Phase 72 job binding

## Objective

Make the existing Phase 72 GSD context explicitly identify job `261211-d13c`
and its already committed phase binding, so the workflow gate can verify the
required relationship without changing product behavior.

## Tasks

1. Add the canonical job identifier and the exact binding-file/phase-directory
   relationship to `72-CONTEXT.md`.
2. Confirm the JSON has `job_id` and `phase_dir`, and that both files are
   tracked on the current job branch. Do not run tests or alter production code.

## Verification

- Read the binding JSON and the amended Context header.
- Inspect Git tracking and the intended diff before committing.
