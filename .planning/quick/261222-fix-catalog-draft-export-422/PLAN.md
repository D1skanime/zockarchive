---
title: Fix local catalog draft export 422
status: in_progress
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Fix local catalog draft export 422

## Goal

Make the existing rights-confirmed Cyberpunk catalog draft export a valid V1
manifest and JSONL shard without weakening the per-field rights gate.

## Steps

1. Trace the UAT export request through the Vue form, endpoint, handler, and
   positive export projection to identify the rejected required field.
2. Keep title identity scalar even when the existing UI stored its display
   locale, while preserving localized descriptions and their independent
   provenance and rights decisions.
3. Update the catalog-domain documentation, run only targeted static checks,
   record the actual result, and commit the repair.

## Verification

- Compile the touched backend module.
- Run the frontend typecheck because the export caller remains typed.
- Do not run tests or browser automation before Root UAT.
